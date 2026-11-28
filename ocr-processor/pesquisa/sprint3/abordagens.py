"""Sprint 3 - Implementacao das abordagens de leitura de placa.

Ver doc/ARCHITECTURE.md secoes 4.1, 4.3 e 5.

A - Baseline Sprint 2  : cinza -> CLAHE -> binarizacao adaptativa -> Tesseract psm 6
B - Pipeline hibrido   : correcao geometrica + normalizacao de iluminacao +
                         ensemble multi-PSM + parser com validacao de dominio
C - LLM multimodal     : ver abordagem_c.py (a leitura e feita pelo modelo)

Todas devolvem o registro de ativo do contrato 4.1:
    codigo, fabricante, modelo, serie, campo_1, campo_2, campo_3
"""
import re
import time

import cv2
import numpy as np
import pytesseract

CAMPOS = ["codigo", "fabricante", "modelo", "serie",
          "campo_1", "campo_2", "campo_3"]

VAZIO = {c: "" for c in CAMPOS}

# Vocabulario fechado vindo do cadastro de ativos da planta (tabela_ativos).
# Usado apenas pela abordagem B, como etapa de validacao contra o cadastro.
FABRICANTES = ["WEG", "SIEMENS", "ABB", "TOSHIBA", "KSB", "GRUNDFOS",
               "SCHNEIDER", "SULZER", "ATLASCOPCO", "INGERSOLL", "KAESER"]

# rotulos dos tres campos numericos, por tipo de ativo (contrato 4.1)
ROTULOS_NUM = {
    "M": ["POT", "TENSAO", "CORRENTE"],
    "B": ["VAZAO", "PRESSAO", "ROTACAO"],
    "C": ["POT", "PRESSAO MAX", "VAZAO"],
    "P": ["TENSAO", "CORRENTE NOM", "GRAU IP"],
}


# ==========================================================================
# ABORDAGEM A - baseline congelado da Sprint 2
# ==========================================================================
def _preproc_a(caminho):
    img = cv2.imread(caminho)
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    contraste = clahe.apply(cinza)
    suave = cv2.bilateralFilter(contraste, d=7, sigmaColor=50, sigmaSpace=50)
    return cv2.adaptiveThreshold(suave, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 25, 10)


def _parse_simples(texto):
    """Parser ingenuo: uma regex por campo, sem validacao nem correcao."""
    campos = dict(VAZIO)
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]

    m = re.search(r"COD\s*ATIVO\s*[:.]?\s*(\S+)", texto, re.I)
    if m:
        campos["codigo"] = m.group(1)
    m = re.search(r"MODELO\s*[:.]?\s*(\S+)", texto, re.I)
    if m:
        campos["modelo"] = m.group(1)
    m = re.search(r"N\s*SERIE\s*[:.]?\s*(\S+)", texto, re.I)
    if m:
        campos["serie"] = m.group(1)
    if linhas:
        campos["fabricante"] = linhas[0]

    # tres primeiros valores numericos que aparecem em linhas rotuladas
    nums = []
    for l in linhas:
        if re.search(r"(POT|TENSAO|CORRENTE|VAZAO|PRESSAO|ROTACAO|GRAU|IP)", l, re.I):
            m = re.search(r"[:.]\s*(IP\s*\d+|[\d.,]+)", l)
            if m:
                nums.append(m.group(1).replace(" ", ""))
    for i, v in enumerate(nums[:3]):
        campos[f"campo_{i + 1}"] = v
    return campos


def abordagem_a(caminho):
    t0 = time.time()
    bin_img = _preproc_a(caminho)
    texto = pytesseract.image_to_string(bin_img, config="--psm 6", lang="eng")
    return {"campos": _parse_simples(texto), "texto_bruto": texto.strip(),
            "tempo_s": round(time.time() - t0, 3)}


# ==========================================================================
# ABORDAGEM B - pipeline hibrido CV + OCR
# ==========================================================================
def _recortar_placa(cinza):
    """Localiza o retangulo da placa e corrige perspectiva/rotacao via warp."""
    h, w = cinza.shape
    borrada = cv2.GaussianBlur(cinza, (5, 5), 0)
    bordas = cv2.Canny(borrada, 30, 120)
    bordas = cv2.dilate(bordas, np.ones((3, 3), np.uint8), iterations=2)
    cnts, _ = cv2.findContours(bordas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return cinza, False
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.25 * h * w:
        return cinza, False
    peri = cv2.arcLength(c, True)
    approx = cv2.approxPolyDP(c, 0.02 * peri, True)
    if len(approx) != 4:
        return cinza, False

    pts = approx.reshape(4, 2).astype("float32")
    s, d = pts.sum(axis=1), np.diff(pts, axis=1).ravel()
    ordenado = np.array([pts[np.argmin(s)], pts[np.argmin(d)],
                         pts[np.argmax(s)], pts[np.argmax(d)]], dtype="float32")
    (tl, tr, br, bl) = ordenado
    lw = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
    lh = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
    if lw < 100 or lh < 60:
        return cinza, False
    dst = np.array([[0, 0], [lw - 1, 0], [lw - 1, lh - 1], [0, lh - 1]], dtype="float32")
    M = cv2.getPerspectiveTransform(ordenado, dst)
    return cv2.warpPerspective(cinza, M, (lw, lh), flags=cv2.INTER_CUBIC,
                               borderValue=int(np.median(cinza))), True


def _deskew(cinza):
    """Corrige rotacao residual pelo angulo dominante das linhas de texto."""
    inv = cv2.bitwise_not(cinza)
    _, th = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(th > 0))
    if coords.shape[0] < 50:
        return cinza
    ang = cv2.minAreaRect(coords.astype(np.float32))[-1]
    ang = -(90 + ang) if ang < -45 else -ang
    if abs(ang) < 0.4 or abs(ang) > 30:
        return cinza
    h, w = cinza.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    return cv2.warpAffine(cinza, M, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def _normalizar_iluminacao(cinza):
    """Divide pela estimativa de fundo: remove gradiente, sombra e reflexo."""
    fundo = cv2.morphologyEx(cinza, cv2.MORPH_CLOSE,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    fundo = cv2.GaussianBlur(fundo, (0, 0), 15)
    norm = cv2.divide(cinza, fundo, scale=255)
    return cv2.normalize(norm, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)


def _remover_ruido_conexo(binaria, area_min=18):
    """Remove componentes conexos pequenos demais para serem caractere."""
    inv = cv2.bitwise_not(binaria)
    n, rot, stats, _ = cv2.connectedComponentsWithStats(inv, connectivity=8)
    saida = np.zeros_like(inv)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= area_min:
            saida[rot == i] = 255
    return cv2.bitwise_not(saida)


def _preproc_b(caminho):
    """Devolve varias versoes da imagem; o ensemble roda OCR em todas."""
    img = cv2.imread(caminho)
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    cinza, _ = _recortar_placa(cinza)
    cinza = _deskew(cinza)

    # upscaling: Tesseract precisa de ~30px de altura de caractere
    h, w = cinza.shape
    fator = max(1.0, 1200.0 / max(w, 1))
    if fator > 1.0:
        cinza = cv2.resize(cinza, None, fx=fator, fy=fator, interpolation=cv2.INTER_CUBIC)

    norm = _normalizar_iluminacao(cinza)
    denoise = cv2.fastNlMeansDenoising(norm, None, h=18, templateWindowSize=7,
                                       searchWindowSize=21)
    denoise = cv2.medianBlur(denoise, 3)
    nitida = cv2.filter2D(denoise, -1, np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]]))

    _, otsu = cv2.threshold(nitida, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    otsu = cv2.morphologyEx(otsu, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    otsu = _remover_ruido_conexo(otsu)

    adapt = cv2.adaptiveThreshold(denoise, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                  cv2.THRESH_BINARY, 31, 12)
    adapt = _remover_ruido_conexo(adapt)
    return [("otsu", otsu), ("adapt", adapt), ("cinza_norm", nitida)]


CONFUSOES_DIGITO = str.maketrans({"O": "0", "o": "0", "Q": "0", "D": "0",
                                  "I": "1", "l": "1", "|": "1",
                                  "S": "5", "B": "8", "Z": "2", "G": "6"})
CONFUSOES_LETRA = str.maketrans({"0": "O", "1": "I", "5": "S", "8": "B"})


def _lev(a, b):
    if a == b:
        return 0
    if not a or not b:
        return max(len(a), len(b))
    ant = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(ant[j] + 1, cur[j - 1] + 1, ant[j - 1] + (ca != cb)))
        ant = cur
    return ant[-1]


def _mais_proximo(cand, vocab, limiar=0.34):
    """Validacao contra o cadastro: encaixa no vocabulario fechado se perto."""
    if not cand:
        return ""
    cand = re.sub(r"[^A-Z]", "", cand.upper())
    if not cand:
        return ""
    melhor, dist = None, 99
    for v in vocab:
        d = _lev(cand, v)
        if d < dist:
            melhor, dist = v, d
    if melhor and dist <= max(1, int(limiar * len(melhor))):
        return melhor
    return cand


SUBTITULOS = [("MOTOR", "M"), ("BOMBA", "B"), ("COMPRESSOR", "C"), ("PAINEL", "P")]

FABRICANTE_TIPO = {"KSB": "B", "GRUNDFOS": "B", "SULZER": "B",
                   "ATLASCOPCO": "C", "INGERSOLL": "C", "KAESER": "C"}


def _inferir_tipo(texto, codigo, fabricante):
    """Deduz o tipo do ativo por pistas independentes, em ordem de confianca."""
    if codigo and codigo[0] in "MBCP":
        return codigo[0]
    for chave, t in SUBTITULOS:
        if chave in texto:
            return t
    if fabricante in FABRICANTE_TIPO:
        return FABRICANTE_TIPO[fabricante]
    if re.search(r"R[O0][T7]ACA[O0]", texto):
        return "B"
    if re.search(r"[I1]P\s*\d{2}", texto) or "GRAU" in texto:
        return "P"
    if re.search(r"PRESSA[O0]\s*MAX", texto):
        return "C"
    if re.search(r"C[O0]RRENTE", texto):
        return "M"
    return ""


def _normalizar_serie(bruto):
    """Encaixa o candidato no formato do cadastro: 2 letras + 10 digitos.

    Varre todas as janelas de 12 caracteres e escolhe a que exige menos
    correcoes de confusao OCR para satisfazer o formato.
    """
    b = re.sub(r"[^A-Z0-9]", "", bruto.upper())
    if len(b) < 12:
        return b
    melhor, custo_melhor = "", 99
    for i in range(len(b) - 11):
        jan = b[i:i + 12]
        corr = jan[:2].translate(CONFUSOES_LETRA) + jan[2:].translate(CONFUSOES_DIGITO)
        if not re.match(r"^[A-Z]{2}\d{10}$", corr):
            continue
        custo = sum(1 for x, y in zip(jan, corr) if x != y)
        if custo < custo_melhor:
            melhor, custo_melhor = corr, custo
    return melhor or b[:12]


def _parse_robusto(texto):
    campos = dict(VAZIO)
    T = texto.upper()
    linhas = [l.strip() for l in T.splitlines() if l.strip()]

    # --- codigo do ativo: formato fechado ^[MBCP]-\d{2}$
    m = re.search(r"C[O0Q]D\s*A[TI]?[I1]V[O0]\s*[:;.\s]\s*([A-Z0-9\-\s]{2,10})", T)
    bruto = m.group(1) if m else ""
    if not bruto:
        m2 = re.search(r"\b([MBCP])\s*[-–—_]\s*(\d{1,2})\b", T)
        if m2:
            bruto = f"{m2.group(1)}-{m2.group(2)}"
    if bruto:
        b = re.sub(r"[^A-Z0-9]", "", bruto)
        mm = re.match(r"^([A-Z])(\d{1,2})", b)
        if mm:
            letra = mm.group(1)
            letra = {"H": "M", "N": "M", "W": "M", "R": "B", "8": "B",
                     "G": "C", "O": "C", "0": "C", "F": "P", "R2": "P"}.get(letra, letra)
            if letra in "MBCP":
                campos["codigo"] = f"{letra}-{int(mm.group(2)):02d}"

    # --- fabricante: primeira linha util, validada contra o cadastro
    for l in linhas[:3]:
        cand = re.sub(r"[^A-Z]", "", l)
        if len(cand) >= 3 and "MOTOR" not in cand and "ELETRICO" not in cand:
            campos["fabricante"] = _mais_proximo(cand, FABRICANTES)
            break

    # --- modelo
    m = re.search(r"M[O0]DEL[O0]\s*[:;.\s]\s*([A-Z0-9\-+]{2,14})", T)
    if m:
        campos["modelo"] = re.sub(r"[^A-Z0-9]", "", m.group(1))

    # --- numero de serie: 2 letras + 10 digitos
    m = re.search(r"N\s*S[EF]R[I1]E\s*[:;.\s]\s*([A-Z0-9]{6,16})", T)
    bruto = m.group(1) if m else ""
    if not bruto:
        m2 = re.search(r"\b([A-Z0-9]{2}\s?\d{8,11})\b", T)
        bruto = m2.group(1) if m2 else ""
    if bruto:
        campos["serie"] = _normalizar_serie(bruto)

    # --- campos numericos, por rotulo
    # o tipo do ativo e inferido de forma independente do codigo: quando o
    # codigo esta ilegivel (reflexo, desgaste) ainda conseguimos saber quais
    # grandezas esperar, pelo subtitulo da placa e pelo conjunto de rotulos.
    tipo = _inferir_tipo(T, campos["codigo"], campos["fabricante"])
    padroes = {
        "POT": r"P[O0][T7]\w*\s*[:;.\s]\s*([\dOISB.,]{1,7})",
        "TENSAO": r"[T7]ENSA[O0]\s*[:;.\s]\s*([\dOISB.,]{1,7})",
        "CORRENTE": r"C[O0]RRENTE\s*(?:N[O0]M)?\s*[:;.\s]\s*([\dOISB.,]{1,7})",
        "VAZAO": r"VAZA[O0]\s*[:;.\s]\s*([\dOISB.,]{1,8})",
        "PRESSAO": r"PRESSA[O0]\s*(?:MAX)?\s*[:;.\s]\s*([\dOISB.,]{1,7})",
        "ROTACAO": r"R[O0][T7]ACA[O0]\s*[:;.\s]\s*([\dOISB.,]{1,7})",
        "IP": r"(?:GRAU\s*)?[I1]P\s*[:;.\s]?\s*(\d{2})",
    }

    def num(chave):
        m = re.search(padroes[chave], T)
        if not m:
            return ""
        v = m.group(1).translate(CONFUSOES_DIGITO).replace(",", ".").strip(".")
        return v if re.match(r"^\d+(\.\d+)?$", v) else ""

    if tipo == "M":
        campos["campo_1"], campos["campo_2"], campos["campo_3"] = num("POT"), num("TENSAO"), num("CORRENTE")
    elif tipo == "B":
        campos["campo_1"], campos["campo_2"], campos["campo_3"] = num("VAZAO"), num("PRESSAO"), num("ROTACAO")
    elif tipo == "C":
        campos["campo_1"], campos["campo_2"], campos["campo_3"] = num("POT"), num("PRESSAO"), num("VAZAO")
    elif tipo == "P":
        ip = num("IP")
        campos["campo_1"], campos["campo_2"] = num("TENSAO"), num("CORRENTE")
        campos["campo_3"] = f"IP{ip}" if ip else ""
    return campos


def _fundir(parciais, pesos=None):
    """Ensemble: para cada campo vence o valor com maior soma de votos.

    Cada variante vota com peso igual a confianca media reportada pelo
    Tesseract naquela imagem - assim uma binarizacao que produziu texto
    limpo pesa mais que uma que produziu texto quebrado.
    """
    if pesos is None:
        pesos = [1.0] * len(parciais)
    final = dict(VAZIO)
    for c in CAMPOS:
        votos = {}
        for i, (p, w) in enumerate(zip(parciais, pesos)):
            v = p.get(c, "")
            if v:
                votos[v] = votos.get(v, 0) + w + (len(parciais) - i) * 1e-4
        if votos:
            final[c] = max(votos.items(), key=lambda kv: kv[1])[0]
    return final


def _confianca(im, cfg):
    """Confianca media das palavras reconhecidas (0-100)."""
    try:
        d = pytesseract.image_to_data(im, config=cfg, lang="eng",
                                      output_type=pytesseract.Output.DICT,
                                      timeout=20)
    except Exception:
        return 1.0
    cs = [float(c) for c, t in zip(d["conf"], d["text"])
          if str(c).lstrip("-").isdigit() and float(c) >= 0 and t.strip()]
    return max(sum(cs) / len(cs), 1.0) if cs else 1.0


def abordagem_b(caminho):
    t0 = time.time()
    variantes = _preproc_b(caminho)
    parciais, textos, pesos = [], [], []
    for nome, im in variantes:
        for psm in ("6", "4", "3"):
            cfg = f"--psm {psm} --oem 3"
            try:
                txt = pytesseract.image_to_string(im, config=cfg, lang="eng",
                                                  timeout=20)
            except RuntimeError:
                txt = ""  # OCR estourou o tempo nesta variante
            conf = _confianca(im, cfg) if txt.strip() else 1.0
            textos.append(f"### {nome} psm{psm} (conf {conf:.1f})\n{txt.strip()}")
            parciais.append(_parse_robusto(txt))
            pesos.append(conf)
    return {"campos": _fundir(parciais, pesos), "texto_bruto": "\n".join(textos),
            "tempo_s": round(time.time() - t0, 3)}


ABORDAGENS = {"A": abordagem_a, "B": abordagem_b}
