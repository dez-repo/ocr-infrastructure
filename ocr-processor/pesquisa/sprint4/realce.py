"""Sprint 4 - Gera a segunda visao (realcada) de cada placa, usada pela C4.

E o mesmo pre-processamento da B4: corrige geometria (recorte + warp +
deskew), sobe a resolucao e aplica deconvolucao de Wiener se a foto esta sem
nitidez; senao, black-hat + CLAHE, que recupera texto sob reflexo e manchas.

Uso: python3 realce.py --conjunto teste|dev
Saida: resultados/<conjunto>/realce/<mesmo nome da imagem>.png
"""
import argparse
import os

import cv2

from abordagem_b4 import _geometria, _upscale, diagnostico, wiener, blackhat_clahe
from executar import CONJUNTOS

BASE = os.path.dirname(os.path.abspath(__file__))


def realcar(caminho):
    cinza = cv2.cvtColor(cv2.imread(caminho), cv2.COLOR_BGR2GRAY)
    geo = _geometria(cinza)
    d = diagnostico(geo)
    if d["nitidez"] < 150:
        return _upscale(wiener(geo, 3.2), 900), "wiener"
    return blackhat_clahe(_upscale(geo, 900)), "blackhat"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--conjunto", choices=CONJUNTOS, default="teste")
    a = ap.parse_args()
    dir_img = os.path.join(CONJUNTOS[a.conjunto], "imagens")
    dst = os.path.join(BASE, "resultados", a.conjunto, "realce")
    os.makedirs(dst, exist_ok=True)
    for nome in sorted(os.listdir(dir_img)):
        im, tipo = realcar(os.path.join(dir_img, nome))
        cv2.imwrite(os.path.join(dst, nome), im)
        print(f"{nome:36s} {tipo}")
