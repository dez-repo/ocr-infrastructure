"""Sprint 4 - Avaliacao das abordagens (protocolo da Sprint 3 + metricas novas).

Mesmo protocolo da secao 6 do ARCHITECTURE.md (normalizacao, acuracia de
campo, exact match, CER, por condicao, por campo), reusando
../sprint3/avaliar.py. Metricas novas da Sprint 4:

  errados_sinalizados : valores errados que a propria abordagem marcou para
                        revisao humana (lista "revisar" na leitura)
  errados_silenciosos : valores errados entregues sem nenhum aviso - o tipo
                        de erro que corrompe o cadastro sem ninguem ver
  campos_revisar      : quantos campos foram marcados para revisao
  chamadas_multimodal : quantas placas precisaram do modelo multimodal

Uso: python3 avaliar4.py --conjunto teste A B C B4 C3n C4 C4r R
Grava resultados/<conjunto>/metricas_*.csv e detalhado_por_imagem.csv.
"""
import argparse
import json
import os
import sys

import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
sys.path.insert(0, BASE)
from avaliar import avaliar, normaliza, CAMPOS  # noqa: E402
from executar import CONJUNTOS  # noqa: E402

NOMES = {
    "A": "A — baseline Sprint 2 (congelada)",
    "B": "B — híbrido CV+OCR (Sprint 3)",
    "C": "C — multimodal (Sprint 3)",
    "B4": "B4 — híbrido refinado",
    "C3n": "C3n — prompt da Sprint 3, leitor atual (controle)",
    "C4": "C4 — multimodal refinado, dúvida anulada",
    "C4r": "C4r — multimodal refinado, dúvida p/ revisão",
    "R": "R — roteamento B4 → C4",
    "Rr": "Rr — roteamento B4 → C4, dúvida p/ revisão",
}
MULTIMODAL = {"C", "C3n", "C4", "C4r"}


def carregar(conjunto, aid):
    with open(os.path.join(BASE, "resultados", conjunto, f"leituras_{aid}.json"), encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--conjunto", choices=CONJUNTOS, default="teste")
    a = ap.parse_args()
    dir_res = os.path.join(BASE, "resultados", a.conjunto)
    with open(os.path.join(CONJUNTOS[a.conjunto], "gabarito.json"), encoding="utf-8") as f:
        gab = json.load(f)

    partes = []
    for aid in a.ids:
        L = carregar(a.conjunto, aid)
        det = avaliar(gab, L, aid)
        sinal, silenc, revis, chamada = [], [], [], []
        for _, r in det.iterrows():
            leit = L[r["arquivo"]]
            rev = set(leit.get("revisar", []))
            g = gab[r["arquivo"]]
            errados = [c for c in CAMPOS
                       if normaliza(leit["campos"][c]) and normaliza(leit["campos"][c]) != normaliza(g[c])]
            sinal.append(sum(c in rev for c in errados))
            silenc.append(sum(c not in rev for c in errados))
            revis.append(len(rev))
            chamada.append(int(aid in MULTIMODAL or leit.get("rota", "B4") != "B4"))
        det["errados_sinalizados"] = sinal
        det["errados_silenciosos"] = silenc
        det["campos_revisar"] = revis
        det["chamou_multimodal"] = chamada
        partes.append(det)
    det = pd.concat(partes, ignore_index=True)
    det.to_csv(os.path.join(dir_res, "detalhado_por_imagem.csv"), index=False)

    n = len(gab) * len(CAMPOS)
    geral = det.groupby("abordagem", sort=False).agg(
        imagens=("arquivo", "count"),
        corretos=("campos_corretos", "sum"),
        abstidos=("campos_abstidos", "sum"),
        errados=("campos_errados", "sum"),
        errados_sinalizados=("errados_sinalizados", "sum"),
        errados_silenciosos=("errados_silenciosos", "sum"),
        campos_revisar=("campos_revisar", "sum"),
        exact_match=("exact_match", "sum"),
        cer_medio=("cer", lambda s: round(s.mean(), 4)),
        tempo_local_medio_s=("tempo_s", lambda s: round(s.mean(), 3)),
        chamadas_multimodal=("chamou_multimodal", "sum"),
    ).reset_index()
    geral.insert(1, "nome", geral["abordagem"].map(NOMES))
    geral.insert(3, "acuracia_campo", (geral["corretos"] / n).round(4))
    geral.to_csv(os.path.join(dir_res, "metricas_geral.csv"), index=False)

    por_cond = (det.groupby(["condicao", "abordagem"], sort=False)["campos_corretos"]
                .agg(lambda s: round(s.sum() / (len(s) * len(CAMPOS)), 4)).unstack()[a.ids])
    por_cond.to_csv(os.path.join(dir_res, "metricas_por_condicao.csv"))
    por_campo = pd.DataFrame({aid: {c: round(g[f"ok_{c}"].mean(), 4) for c in CAMPOS}
                              for aid, g in det.groupby("abordagem", sort=False)})[a.ids]
    por_campo.to_csv(os.path.join(dir_res, "metricas_por_campo.csv"))

    pd.set_option("display.width", 200)
    print(geral.drop(columns=["nome"]).to_string(index=False))
    print()
    print(por_cond.round(3).to_string())


if __name__ == "__main__":
    main()
