"""Sprint 4 - Figuras do relatorio e da apresentacao.

Uso: python3 figuras4.py   (depois de avaliar4.py nos dois conjuntos)
Saida: resultados/figs/*.png
"""
import json
import os
import sys

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
sys.path.insert(0, BASE)
from avaliar import normaliza, CAMPOS  # noqa: E402
from abordagem_b4 import _geometria, _upscale, wiener, blackhat_clahe  # noqa: E402

FIG = os.path.join(BASE, "resultados", "figs")
os.makedirs(FIG, exist_ok=True)
TXT, TXT2, GRADE = "#191919", "#666666", "#e6e6e6"
S3, S4 = "#9c9c9c", "#257de0"
OK, ABST, ERR_S, ERR_X = "#008a17", "#f2a600", "#f47230", "#ec4647"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRADE,
                     "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT,
                     "axes.spines.top": False, "axes.spines.right": False})

ORDEM = ["A", "B", "B4", "C", "C3n", "C4", "C4r", "R", "Rr"]
ROT = {"A": "A  baseline Sprint 2", "B": "B  híbrido (S3)", "B4": "B4 híbrido refinado",
       "C": "C  multimodal (S3)", "C3n": "C3n controle: prompt S3, leitor atual",
       "C4": "C4 multimodal, dúvida anulada", "C4r": "C4r multimodal, dúvida → revisão*",
       "R": "R  roteamento B4 → C4", "Rr": "Rr roteamento, dúvida → revisão*"}
SPRINT = {"A": 3, "B": 3, "C": 3, "C3n": 3, "B4": 4, "C4": 4, "C4r": 4, "R": 4, "Rr": 4}
POS_TESTE = {"C4r", "Rr"}


def geral(conj):
    g = pd.read_csv(os.path.join(BASE, "resultados", conj, "metricas_geral.csv")).set_index("abordagem")
    return g.loc[[a for a in ORDEM if a in g.index]]


def fig_evolucao():
    g = geral("teste")
    ids = list(g.index)[::-1]
    y = np.arange(len(ids))
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, gridspec_kw={"wspace": 0.08})
    for ax, col, titulo, fmt in [(axs[0], "acuracia_campo", "Acurácia de campo", lambda v: f"{v*100:.1f}%".replace(".", ",")),
                                 (axs[1], "errados_silenciosos", "Valores errados entregues sem aviso", lambda v: f"{int(v)}")]:
        vals = g.loc[ids, col].values
        cores = [S4 if SPRINT[a] == 4 else S3 for a in ids]
        bars = ax.barh(y, vals, color=cores, height=0.62, edgecolor="white", linewidth=2)
        for b, a in zip(bars, ids):
            if a in POS_TESTE:
                b.set_hatch("///")
                b.set_edgecolor("white")
            if a == "C3n":
                b.set_alpha(0.55)
        for yi, v in zip(y, vals):
            ax.text(v + (0.01 if col == "acuracia_campo" else 0.6), yi, fmt(v), va="center", fontsize=9, color=TXT)
        ax.set_title(titulo, loc="left", fontsize=11, color=TXT, fontweight="bold")
        ax.xaxis.grid(True, color=GRADE, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
        if col == "acuracia_campo":
            ax.set_xlim(0, 1.12)
            ax.set_xticks([0, .25, .5, .75, 1])
            ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
        else:
            ax.set_xlim(0, max(vals) * 1.15)
    axs[0].set_yticks(y)
    axs[0].set_yticklabels([ROT[a] for a in ids])
    fig.legend(handles=[Patch(color=S3, label="Sprint 3 (e controle)"), Patch(color=S4, label="Sprint 4, congelado antes do teste"),
                        Patch(facecolor=S4, hatch="///", edgecolor="white", label="* modo definido depois do teste")],
               loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.55, -0.02))
    fig.subplots_adjust(left=0.27, right=0.98, top=0.9, bottom=0.16)
    fig.savefig(os.path.join(FIG, "evolucao_teste.png"), dpi=170)
    plt.close(fig)


def fig_composicao(conj):
    g = geral(conj)
    ids = list(g.index)[::-1]
    tot = g["corretos"] + g["abstidos"] + g["errados"]
    partes = [("corretos", "correto", OK), ("abstidos", "campo vazio (abstenção)", ABST),
              ("errados_sinalizados", "errado, marcado p/ revisão", ERR_S),
              ("errados_silenciosos", "errado, sem aviso", ERR_X)]
    fig, ax = plt.subplots(figsize=(10, 4.4))
    esq = np.zeros(len(ids))
    for col, rot, cor in partes:
        v = (g.loc[ids, col] / tot.loc[ids]).values
        ax.barh(ids, v, left=esq, color=cor, height=0.62, edgecolor="white", linewidth=2, label=rot)
        esq += v
    for i, a in enumerate(ids):
        ax.text(1.01, i, f"{int(g.loc[a,'corretos'])} / {int(g.loc[a,'abstidos'])} / {int(g.loc[a,'errados'])}",
                va="center", fontsize=8.5, color=TXT2)
    ax.text(1.01, len(ids) - 0.35, "certo / vazio / errado", fontsize=8, color=TXT2)
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels([ROT[a] for a in ids])
    ax.set_xlim(0, 1)
    ax.set_xticks([0, .25, .5, .75, 1])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.tick_params(axis="y", length=0)
    n = int(tot.iloc[0])
    ax.set_title(f"Composição das {n} saídas por abordagem — conjunto {conj}", loc="left",
                 fontsize=11, color=TXT, fontweight="bold")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.08), ncol=4, frameon=False, fontsize=9)
    fig.subplots_adjust(left=0.29, right=0.86, top=0.9, bottom=0.18)
    fig.savefig(os.path.join(FIG, f"composicao_{conj}.png"), dpi=170)
    plt.close(fig)


def fig_condicao():
    c = pd.read_csv(os.path.join(BASE, "resultados", "teste", "metricas_por_condicao.csv")).set_index("condicao")
    cols = [a for a in ["B", "B4", "C", "C4", "C4r", "R", "Rr"] if a in c.columns]
    c = c[cols].loc[c[cols].mean(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.imshow(c.values, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#f2f7fd", "#1a5fb4"]),
              vmin=0, vmax=1, aspect="auto")
    for i in range(c.shape[0]):
        for j in range(c.shape[1]):
            v = c.values[i, j]
            ax.text(j, i, f"{v*100:.0f}", ha="center", va="center", fontsize=9,
                    color="white" if v > 0.6 else TXT)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols)
    ax.set_yticks(range(c.shape[0]))
    ax.set_yticklabels([s.replace("_", " ") for s in c.index])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(cols)), minor=True)
    ax.set_yticks(np.arange(-.5, c.shape[0]), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    ax.set_title("Acurácia de campo (%) por condição — teste", loc="left", fontsize=11, color=TXT, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "por_condicao_teste.png"), dpi=170)
    plt.close(fig)


def fig_etapas():
    dir_img = os.path.join(BASE, "..", "sprint3", "dataset", "imagens")
    casos = [("B-04_desfoque.png", "wiener", "desfoque σ=3,4"),
             ("M-09_reflexo_especular.png", "blackhat", "reflexo especular"),
             ("B-07_desgaste_oclusao.png", "blackhat", "desgaste/oclusão")]
    fig, axs = plt.subplots(len(casos), 2, figsize=(9, 8.2))
    for i, (nome, tipo, rot) in enumerate(casos):
        orig = cv2.cvtColor(cv2.imread(os.path.join(dir_img, nome)), cv2.COLOR_BGR2GRAY)
        geo = _geometria(orig)
        proc = _upscale(wiener(geo, 3.2), 900) if tipo == "wiener" else blackhat_clahe(_upscale(geo, 900))
        for j, (im, t) in enumerate([(orig, f"{rot} — original"),
                                     (proc, "Wiener (σ=3,2)" if tipo == "wiener" else "black-hat + CLAHE")]):
            axs[i, j].imshow(im, cmap="gray", vmin=0, vmax=255)
            axs[i, j].set_title(t, fontsize=9.5, color=TXT, loc="left")
            axs[i, j].axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "etapas_b4.png"), dpi=150)
    plt.close(fig)


def fig_evidencia(aid, arq):
    with open(os.path.join(BASE, "..", "sprint3", "dataset", "gabarito.json"), encoding="utf-8") as f:
        gab = json.load(f)
    with open(os.path.join(BASE, "resultados", "teste", f"leituras_{aid}.json"), encoding="utf-8") as f:
        L = json.load(f)
    nomes = sorted(gab)
    cores = {"ok": OK, "vazio": ABST, "rev": ERR_S, "err": ERR_X}
    fig, ax = plt.subplots(figsize=(9.5, 10.5))
    for i, n in enumerate(nomes):
        r = L[n]
        for j, c in enumerate(CAMPOS):
            g, p = normaliza(gab[n][c]), normaliza(r["campos"][c])
            k = "ok" if g == p else ("vazio" if not p else ("rev" if c in r.get("revisar", []) else "err"))
            ax.add_patch(plt.Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=cores[k]))
            if c in r.get("revisar", []) and k == "ok":
                ax.text(j + 0.5, i + 0.52, "rev", ha="center", va="center", fontsize=7, color="white")
        rota = r.get("rota", "")
        ax.text(7.15, i + 0.52, rota, va="center", fontsize=8, color=TXT2)
    ax.set_xlim(0, 8.3)
    ax.set_ylim(len(nomes), 0)
    ax.set_xticks([j + 0.5 for j in range(7)])
    ax.set_xticklabels(["código", "fabric.", "modelo", "série", "num 1", "num 2", "num 3"], fontsize=9)
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(nomes))])
    ax.set_yticklabels([n.replace(".png", "").replace("_", " ") for n in nomes], fontsize=8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(handles=[Patch(color=OK, label="correto"), Patch(color=ABST, label="vazio"),
                       Patch(color=ERR_S, label="errado, marcado p/ revisão"), Patch(color=ERR_X, label="errado, sem aviso")],
              loc="upper center", bbox_to_anchor=(0.45, -0.005), ncol=4, frameon=False, fontsize=8.5)
    ax.set_title(f"{ROT[aid]} — saída campo a campo nas 30 imagens de teste", loc="left", fontsize=10.5,
                 color=TXT, fontweight="bold", pad=28)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, arq), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    fig_evolucao()
    fig_composicao("teste")
    fig_composicao("dev")
    fig_condicao()
    fig_etapas()
    fig_evidencia("R", "evidencia_R_teste.png")
    fig_evidencia("Rr", "evidencia_Rr_teste.png")
    print("\n".join(sorted(os.listdir(FIG))))
