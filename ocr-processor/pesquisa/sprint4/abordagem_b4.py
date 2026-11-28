"""Sprint 4 - Abordagem B4: pipeline hibrido CV+OCR refinado.

Parte da abordagem B da Sprint 3 (../sprint3/abordagens.py, intocada) e
acrescenta, com base nos erros de B no teste da Sprint 3 e calibrado SO no
conjunto dev:

1. Diagnostico da imagem antes do OCR (nitidez e area saturada), para que as
   variantes caras so rodem quando o problema existe.
2. Duas variantes novas de pre-processamento:
   - deconvolucao de Wiener (PSF gaussiana) para imagens sem nitidez -
     desfoque era 14% em B;
   - black-hat em tons de cinza + CLAHE, que isola o traco escuro do texto
     do fundo claro e devolve contraste ao texto sob reflexo ou mancha -
     reflexo era 62% em B, pior que o baseline.
3. Parser v4 (parser_v4.py): rotulos por casamento aproximado e serie
   reconstruida pela regra do cadastro.
4. Fusao com exigencia de consenso: o valor vencedor de cada campo precisa
   reunir uma fracao minima do peso de todas as variantes; abaixo disso o
   campo fica vazio.
5. Validacao de dominio (validacao.py): valor que viola regra vira vazio.

Saida no contrato 4.3, com dois extras usados pelo roteamento:
  "suporte": {campo: fracao do peso das variantes que votou no valor final}
  "rejeitados": [motivos da validacao]
"""
import os
import sys
import time

import cv2
import numpy as np
import pytesseract

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
sys.path.insert(0, BASE)
import abordagens as s3  # noqa: E402
from parser_v4 import parse_v4, dica_tipo  # noqa: E402
from validacao import validar, CAMPOS  # noqa: E402

# parametros calibrados no conjunto dev (ver resultados/dev/calibracao.md)
LIMIAR_NITIDEZ = 350.0     # variancia do laplaciano (imagem esticada) abaixo disso = sem nitidez
LIMIAR_SATURACAO = 0.10    # fracao de pixels quase brancos (so informativo no diagnostico)
SIGMAS_WIENER = (3.2, 2.0)
K_WIENER = 0.001
SUPORTE_MIN = 0.40
POTENCIA_CONF = 2         # peso do voto = confianca do Tesseract ao quadrado


def diagnostico(cinza):
    p2, p98 = np.percentile(cinza, (2, 98))
    esticada = np.clip((cinza.astype(np.float32) - p2) / max(p98 - p2, 1) * 255, 0, 255).astype(np.float32)
    nitidez = float(cv2.Laplacian(esticada, cv2.CV_32F).var())
    saturacao = float((cinza >= 245).mean())
    return {"nitidez": round(nitidez, 1), "saturacao": round(saturacao, 4),
            "sem_nitidez": nitidez < LIMIAR_NITIDEZ,
            "reflexo": saturacao > LIMIAR_SATURACAO}


def _psf(s):
    n = int(6 * s) | 1
    k = cv2.getGaussianKernel(n, s)
    return (k @ k.T).astype(np.float32)


def wiener(cinza, sigma, K=K_WIENER):
    f = cinza.astype(np.float32) / 255.0
    h = np.zeros_like(f)
    p = _psf(sigma)
    h[:p.shape[0], :p.shape[1]] = p
    h = np.roll(h, (-(p.shape[0] // 2), -(p.shape[1] // 2)), (0, 1))
    H = np.fft.fft2(h)
    out = np.real(np.fft.ifft2(np.conj(H) / (np.abs(H) ** 2 + K) * np.fft.fft2(f)))
    return np.clip(out * 255, 0, 255).astype(np.uint8)


def blackhat_clahe(cinza):
    g = cv2.GaussianBlur(cinza, (0, 0), 1.0)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
    bh = cv2.normalize(bh, None, 0, 255, cv2.NORM_MINMAX)
    return 255 - cv2.createCLAHE(3.0, (8, 8)).apply(bh)


def _geometria(cinza):
    cinza, _ = s3._recortar_placa(cinza)
    return s3._deskew(cinza)


def _upscale(cinza, alvo=1200.0):
    f = max(1.0, alvo / max(cinza.shape[1], 1))
    return cv2.resize(cinza, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC) if f > 1 else cinza


def variantes(caminho):
    """(nome, imagem, psms). As 3 primeiras sao as da Sprint 3."""
    img = cv2.imread(caminho)
    cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    geo = _geometria(cinza)
    diag = diagnostico(geo)
    vs = [(n, im, ("6", "4", "3")) for n, im in s3._preproc_b(caminho)]
    if diag["sem_nitidez"]:
        for s in SIGMAS_WIENER:
            vs.append((f"wiener{s}", _upscale(wiener(geo, s)), ("6", "4")))
    vs.append(("blackhat", blackhat_clahe(_upscale(geo)), ("6", "4")))
    return vs, diag


def _ocr(im, psm):
    cfg = f"--psm {psm} --oem 3"
    try:
        d = pytesseract.image_to_data(im, config=cfg, lang="eng", timeout=20,
                                      output_type=pytesseract.Output.DICT)
    except RuntimeError:
        return "", 1.0
    linhas, confs = {}, []
    for i, t in enumerate(d["text"]):
        if not t.strip():
            continue
        chave = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
        linhas.setdefault(chave, []).append(t)
        c = float(d["conf"][i])
        if c >= 0:
            confs.append(c)
    texto = "\n".join(" ".join(p) for _, p in sorted(linhas.items()))
    return texto, max(sum(confs) / len(confs), 1.0) if confs else 1.0


def fundir(parciais, pesos):
    """Voto ponderado por campo + fracao de suporte do vencedor."""
    total = sum(pesos) or 1.0
    final, suporte = {}, {}
    for c in CAMPOS:
        votos = {}
        for p, w in zip(parciais, pesos):
            if p.get(c):
                votos[p[c]] = votos.get(p[c], 0.0) + w
        if votos:
            v, s = max(votos.items(), key=lambda kv: kv[1])
            final[c], suporte[c] = v, round(s / total, 3)
        else:
            final[c], suporte[c] = "", 0.0
    return final, suporte


def ler(caminho, suporte_min=SUPORTE_MIN):
    t0 = time.time()
    vs, diag = variantes(caminho)
    parciais, pesos, textos, dicas = [], [], [], []
    for nome, im, psms in vs:
        for psm in psms:
            txt, conf = _ocr(im, psm)
            textos.append(f"### {nome} psm{psm} (conf {conf:.1f})\n{txt}")
            parciais.append(parse_v4(txt))
            pesos.append(conf ** POTENCIA_CONF)
            d = dica_tipo(txt.upper())
            if d:
                dicas.append(d)
    bruto, suporte = fundir(parciais, pesos)
    filtrado = {c: (v if suporte[c] >= suporte_min else "") for c, v in bruto.items()}
    dica = max(set(dicas), key=dicas.count) if dicas else ""
    campos, motivos = validar(filtrado, dica)
    motivos += [f"{c}={bruto[c]!r}: suporte {suporte[c]:.2f} < {suporte_min}"
                for c in CAMPOS if bruto[c] and not filtrado[c]]
    return {"campos": campos, "texto_bruto": "\n".join(textos),
            "tempo_s": round(time.time() - t0, 3), "suporte": suporte,
            "fusao_bruta": bruto, "dica_tipo": dica, "diagnostico": diag,
            "rejeitados": motivos}


def abordagem_b4(caminho):
    return ler(caminho)
