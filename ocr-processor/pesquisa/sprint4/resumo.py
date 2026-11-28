"""Resumo rapido de uma ou mais abordagens num conjunto (uso durante o ajuste).

Uso: python3 resumo.py --conjunto dev B B4 [--erros]
"""
import argparse
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
from avaliar import avaliar, CAMPOS, normaliza  # noqa: E402
from executar import CONJUNTOS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("ids", nargs="+")
ap.add_argument("--conjunto", default="dev")
ap.add_argument("--erros", action="store_true")
a = ap.parse_args()
gab = json.load(open(os.path.join(CONJUNTOS[a.conjunto], "gabarito.json"), encoding="utf-8"))
import pandas as pd  # noqa: E402
dets = []
for aid in a.ids:
    L = json.load(open(os.path.join(BASE, "resultados", a.conjunto, f"leituras_{aid}.json"), encoding="utf-8"))
    dets.append(avaliar(gab, L, aid))
    if a.erros:
        for n, g in gab.items():
            p = L[n]["campos"]
            e = [(c, g[c], p[c]) for c in CAMPOS if normaliza(g[c]) != normaliza(p[c])]
            if e:
                print(aid, n, e)
d = pd.concat(dets)
n = len(gab) * 7
print(d.groupby("abordagem").agg(acc=("campos_corretos", lambda s: round(s.sum() / n, 4)),
                                  em=("exact_match", "sum"), abst=("campos_abstidos", "sum"),
                                  err=("campos_errados", "sum"), t=("tempo_s", "mean")).round(3).to_string())
print((d.groupby(["condicao", "abordagem"])["campos_corretos"].sum()
       / (d.groupby(["condicao", "abordagem"]).size() * 7)).unstack().round(3).to_string())
