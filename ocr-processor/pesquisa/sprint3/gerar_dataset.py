"""Sprint 3 - Geracao do conjunto de teste de 30 placas de identificacao.

Ver doc/ARCHITECTURE.md secoes 4.1, 4.2 e 6.

Gera 30 imagens sinteticas de placas de identificacao de ativos industriais
(motores, bombas, compressores e paineis eletricos), cada uma sob uma
condicao de degradacao controlada que reproduz um problema real de captura
em campo. Escreve tambem o gabarito (ground truth) usado na avaliacao.

Uso:  python3 gerar_dataset.py
"""
import json
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

random.seed(42)
np.random.seed(42)

BASE = os.path.dirname(os.path.abspath(__file__))
DIR_IMG = os.path.join(BASE, "dataset", "imagens")
DIR_DATA = os.path.join(BASE, "dataset")
os.makedirs(DIR_IMG, exist_ok=True)

FONTE_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONTE_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# --------------------------------------------------------------------------
# 1. Catalogo de ativos (30 placas)
# --------------------------------------------------------------------------
# campo_1..3 seguem o contrato da secao 4.1 do ARCHITECTURE.md.

ROTULOS = {
    "M": ("POT", "kW", "TENSAO", "V", "CORRENTE", "A"),
    "B": ("VAZAO", "m3/h", "PRESSAO", "bar", "ROTACAO", "rpm"),
    "C": ("POT", "kW", "PRESSAO MAX", "bar", "VAZAO", "l/s"),
    "P": ("TENSAO", "V", "CORRENTE NOM", "A", "GRAU IP", ""),
}

TIPOS = {"M": "Motor eletrico", "B": "Bomba centrifuga",
         "C": "Compressor de ar", "P": "Painel eletrico"}

ATIVOS = [
    # motores (10)
    ("M-01", "WEG",         "W22",        "WG2024118872", "22.0", "380", "42.5"),
    ("M-02", "SIEMENS",     "1LE0",       "SI2022004471", "18.5", "380", "36.1"),
    ("M-03", "ABB",         "M3BP",       "AB2025771203", "11.0", "220", "33.8"),
    ("M-04", "TOSHIBA",     "EQPGLOBAL",  "TS2018339905", "7.5",  "220", "24.2"),
    ("M-05", "WEG",         "W21",        "WG2021450018", "37.0", "440", "58.7"),
    ("M-06", "SIEMENS",     "1LA7",       "SI2019887340", "5.5",  "380", "11.4"),
    ("M-07", "ABB",         "M2BAX",      "AB2023610094", "45.0", "440", "72.9"),
    ("M-08", "WEG",         "W22MAGNET",  "WG2026003317", "15.0", "380", "28.6"),
    ("M-09", "TOSHIBA",     "TEFC",       "TS2020774125", "30.0", "440", "48.3"),
    ("M-10", "SIEMENS",     "1PH8",       "SI2024129806", "3.0",  "220", "9.8"),
    # bombas (8)
    ("B-01", "KSB",         "MEGANORM",   "KS2021330471", "120.0", "6.5",  "1750"),
    ("B-02", "KSB",         "ETANORM",    "KS2023118820", "85.0",  "4.2",  "1450"),
    ("B-03", "GRUNDFOS",    "NB65",       "GF2022905513", "210.0", "8.0",  "2900"),
    ("B-04", "SCHNEIDER",   "SPX40",      "SC2019447102", "45.0",  "3.1",  "1450"),
    ("B-05", "GRUNDFOS",    "CR15",       "GF2025660348", "17.5",  "10.4", "3500"),
    ("B-06", "KSB",         "MULTITEC",   "KS2018223967", "60.0",  "12.0", "2900"),
    ("B-07", "SULZER",      "AHLSTAR",    "SU2024810255", "330.0", "5.8",  "1180"),
    ("B-08", "GRUNDFOS",    "NK80",       "GF2020571684", "150.0", "7.3",  "1750"),
    # compressores (6)
    ("C-01", "ATLASCOPCO",  "GA22",       "AC2022640119", "22.0", "8.5",  "58.0"),
    ("C-02", "ATLASCOPCO",  "GA37",       "AC2024117553", "37.0", "10.0", "94.5"),
    ("C-03", "INGERSOLL",   "R55I",       "IR2021880204", "55.0", "7.5",  "152.0"),
    ("C-04", "KAESER",      "BSD75",      "KA2023309476", "75.0", "13.0", "128.5"),
    ("C-05", "ATLASCOPCO",  "GA15",       "AC2019452731", "15.0", "9.0",  "40.2"),
    ("C-06", "KAESER",      "ASD40",      "KA2025718063", "40.0", "8.0",  "101.7"),
    # paineis (6)
    ("P-01", "SCHNEIDER",   "PRISMAP",    "SC2022550138", "440", "630",  "IP54"),
    ("P-02", "SCHNEIDER",   "BLOKSET",    "SC2020991447", "380", "1250", "IP55"),
    ("P-03", "SIEMENS",     "SIVACON",    "SI2023204866", "440", "800",  "IP42"),
    ("P-04", "ABB",         "MNS",        "AB2021736510", "690", "2000", "IP31"),
    ("P-05", "SCHNEIDER",   "OKKEN",      "SC2025083924", "380", "400",  "IP54"),
    ("P-06", "SIEMENS",     "8PU",        "SI2018619275", "220", "250",  "IP65"),
]

# --------------------------------------------------------------------------
# 2. Condicoes de degradacao (10 condicoes x 3 imagens cada)
# --------------------------------------------------------------------------
CONDICOES = [
    "nominal",
    "baixo_contraste",
    "iluminacao_desigual",
    "reflexo_especular",
    "desfoque",
    "ruido_alto",
    "rotacao",
    "perspectiva",
    "baixa_resolucao",
    "desgaste_oclusao",
]

PARAMS = {
    "nominal":             dict(contraste=1.05, ruido=3,  blur=0.0, rot=0,   persp=0.00, escala=1.0,  glare=0, gradiente=0, desgaste=0),
    "baixo_contraste":     dict(contraste=0.30, ruido=7,  blur=0.0, rot=-2,  persp=0.00, escala=1.0,  glare=0, gradiente=0, desgaste=0),
    "iluminacao_desigual": dict(contraste=0.95, ruido=6,  blur=0.0, rot=1,   persp=0.00, escala=1.0,  glare=0, gradiente=1, desgaste=0),
    "reflexo_especular":   dict(contraste=1.0,  ruido=6,  blur=0.4, rot=0,   persp=0.00, escala=1.0,  glare=1, gradiente=0, desgaste=0),
    "desfoque":            dict(contraste=1.0,  ruido=5,  blur=3.4, rot=0,   persp=0.00, escala=1.0,  glare=0, gradiente=0, desgaste=0),
    "ruido_alto":          dict(contraste=0.8,  ruido=48, blur=0.0, rot=0,   persp=0.00, escala=1.0,  glare=0, gradiente=0, desgaste=0),
    "rotacao":             dict(contraste=1.0,  ruido=5,  blur=0.0, rot=17,  persp=0.00, escala=1.0,  glare=0, gradiente=0, desgaste=0),
    "perspectiva":         dict(contraste=1.0,  ruido=5,  blur=0.3, rot=0,   persp=0.26, escala=1.0,  glare=0, gradiente=0, desgaste=0),
    "baixa_resolucao":     dict(contraste=1.0,  ruido=7,  blur=0.0, rot=0,   persp=0.00, escala=0.24, glare=0, gradiente=0, desgaste=0),
    "desgaste_oclusao":    dict(contraste=0.75, ruido=20, blur=1.4, rot=3,   persp=0.00, escala=1.0,  glare=0, gradiente=0, desgaste=1),
}

# distribuicao: cada condicao aparece 3x, espalhada entre os tipos de ativo
ORDEM_CONDICOES = [CONDICOES[i % 10] for i in range(30)]
random.Random(7).shuffle(ORDEM_CONDICOES)

L, A = 620, 380  # dimensoes base da placa


def desenhar_placa(codigo, fabricante, modelo, serie, c1, c2, c3):
    """Desenha a placa limpa, antes de qualquer degradacao."""
    tipo = codigo[0]
    r1, u1, r2, u2, r3, u3 = ROTULOS[tipo]
    fundo = {"M": (232, 232, 226), "B": (226, 231, 234),
             "C": (234, 230, 224), "P": (228, 233, 228)}[tipo]

    img = Image.new("RGB", (L, A), color=fundo)
    d = ImageDraw.Draw(img)
    f_tit = ImageFont.truetype(FONTE_BOLD, 34)
    f_sub = ImageFont.truetype(FONTE_BOLD, 21)
    f_cor = ImageFont.truetype(FONTE_MONO, 23)

    d.rectangle([5, 5, L - 6, A - 6], outline=(70, 70, 70), width=5)
    d.line([18, 66, L - 19, 66], fill=(70, 70, 70), width=2)

    d.text((20, 22), fabricante, font=f_tit, fill=(8, 8, 8))
    d.text((20, 78), f"{TIPOS[tipo].upper()}", font=f_sub, fill=(45, 45, 45))

    linhas = [
        f"MODELO: {modelo}",
        f"COD ATIVO: {codigo}",
        f"{r1}: {c1} {u1}".strip(),
        f"{r2}: {c2} {u2}".strip(),
        f"{r3}: {c3} {u3}".strip(),
        f"N SERIE: {serie}",
    ]
    y = 116
    for ln in linhas:
        d.text((22, y), ln, font=f_cor, fill=(16, 16, 16))
        y += 40
    return img


def aplicar_degradacao(img, p):
    arr = np.array(img).astype(np.float32)

    # iluminacao desigual: gradiente diagonal
    if p["gradiente"]:
        h, w = arr.shape[:2]
        gx = np.linspace(-115, 95, w)[None, :]
        gy = np.linspace(-85, 70, h)[:, None]
        arr += (gx + gy)[:, :, None]

    # reflexo especular: mancha clara saturada sobre parte do texto
    if p["glare"]:
        h, w = arr.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        cx, cy, sx, sy = w * 0.55, h * 0.48, w * 0.26, h * 0.30
        g = np.exp(-(((xx - cx) ** 2) / (2 * sx ** 2) + ((yy - cy) ** 2) / (2 * sy ** 2)))
        g = np.clip(g * 1.35, 0, 1)[:, :, None]
        arr = arr * (1 - g) + 255.0 * g

    # desgaste: riscos e manchas escuras irregulares
    if p["desgaste"]:
        h, w = arr.shape[:2]
        rng = np.random.RandomState(11)
        for _ in range(16):
            x0, y0 = rng.randint(20, w - 40), rng.randint(20, h - 30)
            lw, lh = rng.randint(40, 150), rng.randint(4, 12)
            arr[y0:y0 + lh, x0:x0 + lw] *= rng.uniform(0.30, 0.7)
        for _ in range(7):
            x0, y0 = rng.randint(20, w - 110), rng.randint(20, h - 80)
            arr[y0:y0 + 62, x0:x0 + 100] = (
                0.35 * arr[y0:y0 + 62, x0:x0 + 100] + 0.65 * 210)

    arr = (arr - 127.5) * p["contraste"] + 127.5
    if p["ruido"] > 0:
        arr += np.random.normal(0, p["ruido"], arr.shape)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    if p["blur"] > 0:
        img = img.filter(ImageFilter.GaussianBlur(p["blur"]))

    # perspectiva: inclinacao horizontal simulando foto de lado
    if p["persp"] > 0:
        w, h = img.size
        dx = p["persp"] * w
        origem = [(0, 0), (w, 0), (w, h), (0, h)]
        destino = [(dx, 0.05 * h), (w, 0), (w - dx, h), (0, 0.95 * h)]
        coef = _coef_perspectiva(destino, origem)
        img = img.transform((w, h), Image.PERSPECTIVE, coef,
                            Image.BICUBIC, fillcolor=(215, 215, 210))

    if p["rot"] != 0:
        img = img.rotate(p["rot"], expand=True, resample=Image.BICUBIC,
                         fillcolor=(215, 215, 210))

    # baixa resolucao: downscale seguido de upscale (perda irreversivel)
    if p["escala"] != 1.0:
        w, h = img.size
        pequena = img.resize((max(1, int(w * p["escala"])), max(1, int(h * p["escala"]))),
                             Image.BILINEAR)
        img = pequena.resize((w, h), Image.BICUBIC)

    return img


def _coef_perspectiva(pa, pb):
    m = []
    for (x, y), (u, v) in zip(pa, pb):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    A_ = np.matrix(m, dtype=float)
    B_ = np.array(pb).reshape(8)
    return np.array(np.dot(np.linalg.inv(A_.T * A_) * A_.T, B_)).reshape(8)


def main():
    gabarito, meta = {}, []
    for i, (codigo, fab, mod, ser, c1, c2, c3) in enumerate(ATIVOS):
        cond = ORDEM_CONDICOES[i]
        img = desenhar_placa(codigo, fab, mod, ser, c1, c2, c3)
        img = aplicar_degradacao(img, PARAMS[cond])
        nome = f"{codigo}_{cond}.png"
        img.save(os.path.join(DIR_IMG, nome))

        gabarito[nome] = {
            "codigo": codigo, "fabricante": fab, "modelo": mod, "serie": ser,
            "campo_1": c1, "campo_2": c2, "campo_3": c3,
            "tipo": TIPOS[codigo[0]], "condicao": cond,
        }
        meta.append((nome, codigo, TIPOS[codigo[0]], cond))

    with open(os.path.join(DIR_DATA, "gabarito.json"), "w", encoding="utf-8") as f:
        json.dump(gabarito, f, ensure_ascii=False, indent=2)

    with open(os.path.join(DIR_DATA, "metadata.csv"), "w", encoding="utf-8") as f:
        f.write("arquivo,codigo,tipo,condicao\n")
        for linha in meta:
            f.write(",".join(linha) + "\n")

    print(f"{len(gabarito)} imagens geradas em {DIR_IMG}")
    from collections import Counter
    for cond, n in sorted(Counter(c for *_, c in meta).items()):
        print(f"  {cond:22s} {n}")


if __name__ == "__main__":
    main()
