"""Sprint 4 - Validacao logica pos-leitura (regras de dominio).

Aplica-se a QUALQUER abordagem (B4, C4): recebe o registro de 7 campos e
devolve (campos_validados, motivos). A regra de ouro, herdada da analise da
Sprint 3, e: valor que viola uma regra de dominio vira campo vazio
(abstencao), porque num cadastro de ativos um valor errado custa mais que um
campo nao lido.

Nenhuma regra usa o gabarito nem a lista de ativos da planta. As regras sao
de dois tipos:

1. Formato do cadastro (ARCHITECTURE.md 4.1): codigo LETRA-NN, serie com
   2 letras + 10 digitos, prefixo da serie = sigla do fabricante, ano de
   fabricacao embutido na serie plausivel, grau IP no formato IEC 60529.
2. Fisica/engenharia: tensoes nominais padronizadas, faixas plausiveis por
   grandeza e coerencia entre campos (corrente do motor compativel com
   potencia e tensao; vazao do compressor compativel com a potencia; letra
   do codigo compativel com o tipo do ativo).
"""
import math
import re

CAMPOS = ["codigo", "fabricante", "modelo", "serie", "campo_1", "campo_2", "campo_3"]

FABRICANTES = ["WEG", "SIEMENS", "ABB", "TOSHIBA", "KSB", "GRUNDFOS",
               "SCHNEIDER", "SULZER", "ATLASCOPCO", "INGERSOLL", "KAESER"]

# sigla do fabricante que abre o numero de serie (regra do cadastro)
PREFIXO_SERIE = {"WEG": "WG", "SIEMENS": "SI", "ABB": "AB", "TOSHIBA": "TS",
                 "KSB": "KS", "GRUNDFOS": "GF", "SCHNEIDER": "SC", "SULZER": "SU",
                 "ATLASCOPCO": "AC", "INGERSOLL": "IR", "KAESER": "KA"}

# tensoes nominais padronizadas trifasicas (IEC 60038 + praticas BR de 220/380/440)
TENSOES_PADRAO = {220, 230, 380, 400, 415, 440, 460, 480, 575, 600, 690}

ANO_MIN, ANO_MAX = 1990, 2026

# faixas plausiveis (min, max) por tipo e campo numerico
FAIXAS = {
    "M": {"campo_1": (0.1, 2000.0), "campo_3": (0.1, 4000.0)},     # kW, A
    "B": {"campo_1": (0.5, 5000.0), "campo_2": (0.2, 40.0),        # m3/h, bar
          "campo_3": (300.0, 3600.0)},                             # rpm
    "C": {"campo_1": (1.0, 1000.0), "campo_2": (3.0, 20.0),        # kW, bar
          "campo_3": (1.0, 3000.0)},                               # l/s
    "P": {"campo_2": (6.0, 6300.0)},                               # A
}


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def tipo_provavel(campos, dica=""):
    """Tipo do ativo pelo codigo; senao pela dica externa (subtitulo, rotulos)."""
    c = campos.get("codigo", "")
    if re.match(r"^[MBCP]-\d{2}$", c):
        return c[0]
    return dica or ""


def validar(campos, dica_tipo=""):
    v = {c: (campos.get(c) or "").strip().upper() for c in CAMPOS}
    motivos = []

    def rejeita(c, motivo):
        if v[c]:
            motivos.append(f"{c}={v[c]!r}: {motivo}")
            v[c] = ""

    # --- formato
    if v["codigo"] and not re.match(r"^[MBCP]-\d{2}$", v["codigo"]):
        rejeita("codigo", "fora do formato LETRA-NN")
    if v["fabricante"] and v["fabricante"] not in FABRICANTES:
        rejeita("fabricante", "fora do vocabulario de fabricantes do cadastro")
    if v["modelo"] and not re.match(r"^[A-Z0-9]{2,14}$", v["modelo"]):
        rejeita("modelo", "caracteres invalidos")
    if v["serie"]:
        if not re.match(r"^[A-Z]{2}\d{10}$", v["serie"]):
            rejeita("serie", "fora do formato 2 letras + 10 digitos")
        else:
            ano = int(v["serie"][2:6])
            pref = PREFIXO_SERIE.get(v["fabricante"])
            if not ANO_MIN <= ano <= ANO_MAX:
                rejeita("serie", f"ano {ano} implausivel")
            elif pref and v["serie"][:2] != pref:
                rejeita("serie", f"prefixo nao corresponde a {v['fabricante']} ({pref})")

    tipo = tipo_provavel(v, dica_tipo)
    if dica_tipo and v["codigo"] and v["codigo"][0] != dica_tipo:
        rejeita("codigo", f"letra incompativel com o tipo lido na placa ({dica_tipo})")
        tipo = dica_tipo

    # --- numericos
    nums = {}
    for c in ("campo_1", "campo_2", "campo_3"):
        if tipo == "P" and c == "campo_3":
            continue
        if v[c]:
            x = _num(v[c])
            if x is None:
                rejeita(c, "nao numerico")
            else:
                nums[c] = x
    if tipo == "P" and v["campo_3"] and not re.match(r"^IP[0-6][0-9]$", v["campo_3"]):
        rejeita("campo_3", "grau IP fora da IEC 60529")

    for c, (lo, hi) in FAIXAS.get(tipo, {}).items():
        if c in nums and not lo <= nums[c] <= hi:
            rejeita(c, f"fora da faixa plausivel [{lo}, {hi}]")
            nums.pop(c)
    c_tensao = {"M": "campo_2", "P": "campo_1"}.get(tipo)
    if c_tensao and c_tensao in nums and int(nums[c_tensao]) not in TENSOES_PADRAO:
        rejeita(c_tensao, "tensao fora das nominais padronizadas")
        nums.pop(c_tensao)

    # --- coerencia entre campos
    if tipo == "M" and "campo_1" in nums and "campo_3" in nums:
        p_w = nums["campo_1"] * 1000
        tensoes = [nums["campo_2"]] if "campo_2" in nums else sorted(TENSOES_PADRAO)
        # I = P / (sqrt(3) . V . eta . cos phi), com eta.cos phi entre 0,55 e 0,95
        ok = any(p_w / (math.sqrt(3) * u * 0.95) <= nums["campo_3"] <= p_w / (math.sqrt(3) * u * 0.55)
                 for u in tensoes)
        if not ok:
            rejeita("campo_3", "corrente incompativel com potencia e tensao")
    if tipo == "C" and "campo_1" in nums and "campo_3" in nums:
        r = nums["campo_3"] / nums["campo_1"]
        if not 1.0 <= r <= 4.5:
            rejeita("campo_3", f"vazao/potencia = {r:.2f} l/s/kW, implausivel")
    return v, motivos
