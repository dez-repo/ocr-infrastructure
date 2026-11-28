"""Abordagem B4: pipeline hibrido CV + OCR refinado na Sprint 4.

Portado de `sprint4/abordagem_b4.py` com os mesmos parametros calibrados
no conjunto dev. No teste de 30 imagens da Sprint 3 levou a acuracia por
campo de 74,8% (B) para 75,7% e os erros de 19 para 9: o que nao passa na
validacao vira campo vazio em vez de valor errado.

Etapas: diagnostico (nitidez) -> variantes de pre-processamento (as 3 da
Sprint 3, Wiener quando falta nitidez, black-hat + CLAHE) -> Tesseract em
varios PSM -> parser v4 -> voto ponderado por confianca ao quadrado com
suporte minimo -> validacao de dominio.

O OCR entra por injecao (`ocr`), para os testes rodarem sem o Tesseract.
"""
import cv2
import numpy as np
import pytesseract

from .base import _deskew, _preproc_b, _recortar_placa
from .parser import dica_tipo, parse_v4
from .validation import CAMPOS, validar

LIMIAR_NITIDEZ = 350.0
SIGMAS_WIENER = (3.2, 2.0)
K_WIENER = 0.001
SUPORTE_MIN = 0.40
POTENCIA_CONF = 2


def diagnostico(cinza):
    p2, p98 = np.percentile(cinza, (2, 98))
    esticada = np.clip((cinza.astype(np.float32) - p2) / max(p98 - p2, 1) * 255, 0, 255).astype(np.float32)
    nitidez = float(cv2.Laplacian(esticada, cv2.CV_32F).var())
    return {"nitidez": round(nitidez, 1), "sem_nitidez": nitidez < LIMIAR_NITIDEZ}


def _psf(sigma):
    n = int(6 * sigma) | 1
    k = cv2.getGaussianKernel(n, sigma)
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


def geometria(cinza):
    recortada, _ = _recortar_placa(cinza)
    return _deskew(recortada)


def _upscale(cinza, alvo=1200.0):
    f = max(1.0, alvo / max(cinza.shape[1], 1))
    is_small = f > 1
    if not is_small:
        return cinza
    return cv2.resize(cinza, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)


def variantes(cinza):
    """[(nome, imagem, psms)] e o diagnostico. As 3 primeiras sao as da Sprint 3."""
    geo = geometria(cinza)
    diag = diagnostico(geo)
    vs = [(nome, im, ("6", "4", "3")) for nome, im in _preproc_b(geo)]
    wiener_vs = [(f"wiener{s}", _upscale(wiener(geo, s)), ("6", "4"))
                 for s in SIGMAS_WIENER] if diag["sem_nitidez"] else []
    return vs + wiener_vs + [("blackhat", blackhat_clahe(_upscale(geo)), ("6", "4"))], diag


def tesseract_data(im, psm):
    """Texto por linha e confianca media (uma chamada image_to_data)."""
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
    conf = max(sum(confs) / len(confs), 1.0) if confs else 1.0
    return texto, conf


def fundir(parciais, pesos):
    """Voto ponderado por campo + fracao de suporte do vencedor."""
    total = sum(pesos) or 1.0
    final, suporte = {}, {}
    for c in CAMPOS:
        votos = {}
        for p, w in zip(parciais, pesos):
            if p.get(c):
                votos[p[c]] = votos.get(p[c], 0.0) + w
        if not votos:
            final[c], suporte[c] = "", 0.0
            continue
        v, s = max(votos.items(), key=lambda kv: kv[1])
        final[c], suporte[c] = v, round(s / total, 3)
    return final, suporte


def ler(cinza, ocr=tesseract_data, suporte_min=SUPORTE_MIN):
    """Le a placa e devolve o registro de 7 campos validado."""
    vs, diag = variantes(cinza)
    parciais, pesos, textos, dicas = [], [], [], []
    for nome, im, psms in vs:
        for psm in psms:
            txt, conf = ocr(im, psm)
            textos.append(txt)
            parciais.append(parse_v4(txt))
            pesos.append(conf ** POTENCIA_CONF)
            dicas += [d for d in [dica_tipo(txt.upper())] if d]
    bruto, suporte = fundir(parciais, pesos)
    filtrado = {c: (v if suporte[c] >= suporte_min else "") for c, v in bruto.items()}
    dica = max(set(dicas), key=dicas.count) if dicas else ""
    campos, motivos = validar(filtrado, dica)
    motivos += [f"{c}={bruto[c]!r}: suporte {suporte[c]:.2f} < {suporte_min}"
                for c in CAMPOS if bruto[c] and not filtrado[c]]
    melhor_texto = max(zip(pesos, textos))[1] if textos else ""
    return {"campos": campos, "texto": melhor_texto, "suporte": suporte,
            "dica_tipo": dica, "diagnostico": diag, "rejeitados": motivos,
            "imagem": vs[-1][1]}
