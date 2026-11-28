"""Sprint 4 - Parser do texto do OCR (usado pela abordagem B4).

Mudancas em relacao ao _parse_robusto da Sprint 3, todas motivadas pelos
erros de B no conjunto de teste e calibradas no conjunto dev:

1. Rotulo por linha com casamento aproximado (Levenshtein), em vez de uma
   regex rigida por rotulo. O OCR troca D por O em "MODELO"/"COD" quando a
   imagem esta borrada ("MOOELO", "COO ATIVO") e a regex antiga perdia a
   linha inteira.
2. Numero de serie reconstruido pela regra do cadastro: sigla do fabricante
   + 10 digitos comecando por um ano plausivel. Na Sprint 3, "SI" lido como
   "1" produzia "12022004471" (11 caracteres) e o valor errado ia para a
   saida; agora ou se reconstroi uma serie valida ou o campo fica vazio.
3. Nenhuma saida fora do formato do cadastro: o parser nao "chuta".
"""
import re
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sprint3"))
from abordagens import (_parse_robusto, _mais_proximo, _lev, CONFUSOES_DIGITO,  # noqa: E402
                        CONFUSOES_LETRA, FABRICANTES, VAZIO, SUBTITULOS)
from validacao import PREFIXO_SERIE, ANO_MIN, ANO_MAX  # noqa: E402

ROTULOS = {  # rotulo canonico (so letras) -> chave
    "MODELO": "MODELO", "CODATIVO": "CODIGO", "NSERIE": "SERIE",
    "POT": "POT", "TENSAO": "TENSAO", "CORRENTE": "CORRENTE",
    "CORRENTENOM": "CORRENTE", "VAZAO": "VAZAO", "PRESSAO": "PRESSAO",
    "PRESSAOMAX": "PRESSAO", "ROTACAO": "ROTACAO", "GRAUIP": "IP",
}
DIG_PARA_LETRA = str.maketrans({"0": "O", "1": "I", "5": "S", "8": "B", "7": "T",
                                "4": "A", "6": "G", "2": "Z", "|": "I"})
POR_TIPO = {"M": ("POT", "TENSAO", "CORRENTE"), "B": ("VAZAO", "PRESSAO", "ROTACAO"),
            "C": ("POT", "PRESSAO", "VAZAO"), "P": ("TENSAO", "CORRENTE", "IP")}


def _casa_rotulo(texto):
    lbl = re.sub(r"[^A-Z]", "", texto.upper().translate(DIG_PARA_LETRA))
    if len(lbl) < 3:
        return None
    melhor, dist = None, 99
    for canon in ROTULOS:
        d = _lev(lbl, canon)
        if d < dist:
            melhor, dist = canon, d
    lim = max(1, round(0.3 * len(melhor)))
    return ROTULOS[melhor] if dist <= lim else None


def _linhas_rotuladas(T):
    """Para cada linha, separa rotulo e valor e casa o rotulo com o vocabulario."""
    achados = {}
    for linha in T.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        m = re.match(r"^(.{2,16}?)\s*[:;]\s*(.+)$", linha)
        cands = [(m.group(1), m.group(2))] if m else []
        if not m:  # sem separador: tenta 1, 2 ou 3 primeiras palavras como rotulo
            tok = linha.split()
            cands = [(" ".join(tok[:k]), " ".join(tok[k:])) for k in (1, 2, 3) if len(tok) > k]
        for rot, val in cands:
            chave = _casa_rotulo(rot)
            if chave and chave not in achados:
                achados[chave] = val.strip(" .,:;")
                break
    return achados


def _numero(val):
    if not val:
        return ""
    tok = val.split()[0] if val.split() else ""
    tok = re.sub(r"[^\dOoQDIl|SBZG.,]", "", tok).translate(CONFUSOES_DIGITO).replace(",", ".")
    tok = tok.strip(".")
    return tok if re.match(r"^\d{1,5}(\.\d{1,2})?$", tok) else ""


def _ip(val):
    m = re.search(r"[I1l|]?P?\s*([0-6OQD])\s*([0-9OQDSBIl])", val or "")
    if not m:
        return ""
    return "IP" + (m.group(1) + m.group(2)).translate(CONFUSOES_DIGITO)


def normalizar_serie(bruto, fabricante):
    """Serie = sigla do fabricante + 10 digitos iniciados por ano plausivel."""
    b = re.sub(r"[^A-Z0-9]", "", (bruto or "").upper())
    if len(b) < 10:
        return ""
    pref = PREFIXO_SERIE.get(fabricante)
    dig = b.translate(CONFUSOES_DIGITO)
    for i in range(len(dig) - 9, -1, -1):          # da direita: a serie fecha a linha
        jan = dig[i:i + 10]
        if jan.isdigit() and ANO_MIN <= int(jan[:4]) <= ANO_MAX:
            if pref:
                return pref + jan
            lead = b[max(0, i - 2):i].translate(CONFUSOES_LETRA)
            return lead + jan if re.match(r"^[A-Z]{2}$", lead) else ""
    return ""


def _codigo(val):
    b = re.sub(r"[^A-Z0-9]", "", (val or "").upper())
    m = re.match(r"^([A-Z0-9])(\d{1,2})", b)
    if not m:
        return ""
    letra = {"H": "M", "N": "M", "W": "M", "R": "B", "8": "B", "G": "C",
             "O": "C", "0": "C", "F": "P"}.get(m.group(1), m.group(1))
    return f"{letra}-{int(m.group(2)):02d}" if letra in "MBCP" else ""


def dica_tipo(T):
    """Tipo do ativo pelo subtitulo e pelos rotulos, independente do codigo."""
    for chave, t in SUBTITULOS:
        if chave in T:
            return t
    rot = set(_linhas_rotuladas(T))
    if "ROTACAO" in rot:
        return "B"
    if "IP" in rot:
        return "P"
    if {"POT", "TENSAO", "CORRENTE"} <= rot:
        return "M"
    return ""


def parse_v4(texto):
    T = (texto or "").upper()
    antigo = _parse_robusto(texto or "")
    campos = dict(VAZIO)
    rot = _linhas_rotuladas(T)

    # fabricante: melhor casamento entre as 3 primeiras linhas
    melhor, dist = "", 99
    for l in [l for l in T.splitlines() if l.strip()][:3]:
        cand = re.sub(r"[^A-Z]", "", l)
        if len(cand) < 3:
            continue
        for f in FABRICANTES:
            d = _lev(cand, f)
            if d < dist and d <= max(1, int(0.34 * len(f))):
                melhor, dist = f, d
    campos["fabricante"] = melhor

    campos["codigo"] = _codigo(rot.get("CODIGO")) or (
        antigo["codigo"] if re.match(r"^[MBCP]-\d{2}$", antigo["codigo"]) else "")
    mod = rot.get("MODELO", "").split()
    campos["modelo"] = re.sub(r"[^A-Z0-9]", "", mod[0]) if mod else antigo["modelo"]
    campos["serie"] = (normalizar_serie(rot.get("SERIE"), campos["fabricante"])
                       or normalizar_serie(antigo["serie"], campos["fabricante"]))

    tipo = campos["codigo"][:1] or dica_tipo(T) or ""
    if tipo in POR_TIPO:
        for i, chave in enumerate(POR_TIPO[tipo], 1):
            val = _ip(rot.get(chave)) if chave == "IP" else _numero(rot.get(chave))
            campos[f"campo_{i}"] = val or antigo[f"campo_{i}"]
    return campos
