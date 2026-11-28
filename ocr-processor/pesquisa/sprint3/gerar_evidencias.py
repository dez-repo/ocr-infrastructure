"""Sprint 3 - Evidencias de execucao (entregavel 3).

Gera em resultados/figs:
  dataset_completo.png   grade com as 30 imagens do conjunto de teste
  pipeline_b_etapas.png  etapas do pre-processamento da abordagem B
  exemplos_saidas.png    saida das 3 abordagens em 4 casos representativos
  arquitetura_abordagens.png  diagrama comparativo das 3 abordagens
"""
import json
import os

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
DIR_IMG = os.path.join(BASE, "dataset", "imagens")
DIR_RES = os.path.join(BASE, "resultados")
DIR_FIG = os.path.join(DIR_RES, "figs")
os.makedirs(DIR_FIG, exist_ok=True)

import abordagens as ab  # noqa: E402

CAMPOS = ["codigo", "fabricante", "modelo", "serie", "campo_1", "campo_2", "campo_3"]
ROT = ["código", "fabricante", "modelo", "nº série", "num. 1", "num. 2", "num. 3"]

gab = json.load(open(os.path.join(BASE, "dataset", "gabarito.json"), encoding="utf-8"))
leit = {a: json.load(open(os.path.join(DIR_RES, f"leituras_{a}.json"), encoding="utf-8"))
        for a in "ABC"}


# --------------------------------------------------------------- 1. dataset
def fig_dataset():
    nomes = sorted(gab)
    fig, axes = plt.subplots(6, 5, figsize=(16, 12))
    for ax, nome in zip(axes.ravel(), nomes):
        ax.imshow(cv2.cvtColor(cv2.imread(os.path.join(DIR_IMG, nome)), cv2.COLOR_BGR2RGB))
        ax.set_title(f"{gab[nome]['codigo']} — {gab[nome]['condicao'].replace('_', ' ')}",
                     fontsize=8)
        ax.axis("off")
    fig.suptitle("Conjunto de teste da Sprint 3 — 30 placas, 10 condições de degradação",
                 fontsize=14, y=0.995)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "dataset_completo.png"), dpi=110)
    plt.close()


# ------------------------------------------------------- 2. pipeline da B
def fig_pipeline_b(nome="M-05_perspectiva.png"):
    caminho = os.path.join(DIR_IMG, nome)
    cinza = cv2.cvtColor(cv2.imread(caminho), cv2.COLOR_BGR2GRAY)
    etapas = [("1. original (cinza)", cinza)]
    rec, ok = ab._recortar_placa(cinza)
    etapas.append((f"2. recorte + perspectiva{'' if ok else ' (não aplicado)'}", rec))
    desk = ab._deskew(rec)
    etapas.append(("3. deskew", desk))
    h, w = desk.shape
    f = max(1.0, 1200.0 / max(w, 1))
    up = cv2.resize(desk, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC) if f > 1 else desk
    etapas.append(("4. upscaling", up))
    norm = ab._normalizar_iluminacao(up)
    etapas.append(("5. normalização de iluminação", norm))
    den = cv2.medianBlur(cv2.fastNlMeansDenoising(norm, None, h=18, templateWindowSize=7,
                                                  searchWindowSize=21), 3)
    nit = cv2.filter2D(den, -1, np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]]))
    etapas.append(("6. denoise + realce", nit))
    _, otsu = cv2.threshold(nit, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    otsu = ab._remover_ruido_conexo(cv2.morphologyEx(otsu, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)))
    etapas.append(("7. Otsu + limpeza de componentes", otsu))

    fig, axes = plt.subplots(2, 4, figsize=(16, 7))
    for ax, (t, im) in zip(axes.ravel(), etapas):
        ax.imshow(im, cmap="gray")
        ax.set_title(t, fontsize=9)
        ax.axis("off")
    axes.ravel()[-1].axis("off")
    axes.ravel()[-1].text(0.5, 0.5, "8. OCR em 3 binarizações × 3 PSM\ne fusão dos campos\npor voto ponderado\npela confiança",
                          ha="center", va="center", fontsize=11)
    fig.suptitle(f"Abordagem B — etapas do pré-processamento ({nome})", fontsize=13)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "pipeline_b_etapas.png"), dpi=120)
    plt.close()


# ------------------------------------------------- 3. exemplos de saida
def fig_exemplos(nomes=("M-08_nominal.png", "B-01_perspectiva.png",
                        "M-09_reflexo_especular.png", "B-07_desgaste_oclusao.png")):
    fig, axes = plt.subplots(len(nomes), 2, figsize=(15, 3.6 * len(nomes)),
                             gridspec_kw={"width_ratios": [1, 1.65]})
    for row, nome in enumerate(nomes):
        ax_img, ax_tab = axes[row]
        ax_img.imshow(cv2.cvtColor(cv2.imread(os.path.join(DIR_IMG, nome)), cv2.COLOR_BGR2RGB))
        ax_img.set_title(f"{gab[nome]['codigo']} — {gab[nome]['condicao'].replace('_',' ')}",
                         fontsize=10, fontweight="bold")
        ax_img.axis("off")

        ax_tab.axis("off")
        dados, cores = [], []
        for c, r in zip(CAMPOS, ROT):
            esperado = gab[nome][c]
            linha = [r, esperado]
            cor = ["#f1f5f9", "#f1f5f9"]
            for a in "ABC":
                v = leit[a][nome]["campos"].get(c, "")
                linha.append(v if v else "—")
                cor.append("#dcfce7" if _igual(v, esperado) else
                           ("#fef3c7" if not v else "#fee2e2"))
            dados.append(linha)
            cores.append(cor)
        t = ax_tab.table(cellText=dados, colLabels=["campo", "esperado", "A", "B", "C"],
                         cellColours=cores, loc="center", cellLoc="left",
                         colWidths=[0.16, 0.24, 0.20, 0.20, 0.20])
        t.auto_set_font_size(False)
        t.set_fontsize(8.5)
        t.scale(1, 1.35)
        for j in range(5):
            t[0, j].set_facecolor("#1e293b")
            t[0, j].set_text_props(color="white", fontweight="bold")
    fig.suptitle("Saída das três abordagens — verde: correto | amarelo: abstenção | vermelho: erro",
                 fontsize=12, y=0.998)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "exemplos_saidas.png"), dpi=120)
    plt.close()


def _igual(a, b):
    n = lambda s: "".join(ch for ch in str(s).upper() if ch.isalnum() or ch == ".")
    x, y = n(a), n(b)
    for v in (x, y):
        pass
    f = lambda s: s.rstrip("0").rstrip(".") if s.replace(".", "").isdigit() and "." in s else s
    return f(x) == f(y)


# ---------------------------------------------- 4. diagrama das abordagens
def fig_arquitetura():
    fig, ax = plt.subplots(figsize=(14, 6.2))
    linhas = [
        ("A", "#94a3b8", ["foto da\nplaca", "cinza + CLAHE", "binarização\nadaptativa",
                          "Tesseract\npsm 6", "regex\nsimples", "7 campos"]),
        ("B", "#2563eb", ["foto da\nplaca", "recorte +\nperspectiva\n+ deskew",
                          "upscaling +\nnormalização de\niluminação + denoise",
                          "Tesseract\n3 binarizações\n× 3 PSM",
                          "parser com\nvalidação de\ndomínio + voto", "7 campos"]),
        ("C", "#059669", ["foto da\nplaca", "(sem pré-processamento —\na imagem original vai\ndireta para o modelo)",
                          "LLM multimodal\n+ prompt de\nextração", "parser\nde JSON", "7 campos"]),
    ]
    for r, (aid, cor, etapas) in enumerate(linhas):
        y = 2 - r
        ax.text(-0.6, y, f"Abordagem {aid}", fontsize=12, fontweight="bold",
                color=cor, va="center", ha="right")
        xs = np.linspace(0.4, 12.4, len(etapas))
        for i, (x, et) in enumerate(zip(xs, etapas)):
            ax.add_patch(mpatches.FancyBboxPatch((x - 0.92, y - 0.34), 1.84, 0.68,
                                                 boxstyle="round,pad=0.05",
                                                 facecolor=cor, alpha=0.16,
                                                 edgecolor=cor, linewidth=1.4))
            ax.text(x, y, et, ha="center", va="center",
                    fontsize=7.4 if len(et) > 40 else 8)
        for i in range(len(etapas) - 1):
            ax.annotate("", xy=(xs[i + 1] - 0.92, y), xytext=(xs[i] + 0.92, y),
                        arrowprops=dict(arrowstyle="->", color=cor, alpha=0.7))

    ax.set_xlim(-3.2, 13.6)
    ax.set_ylim(-0.4, 2.9)
    ax.axis("off")
    ax.set_title("Sprint 3 — as três abordagens de leitura de placa avaliadas", fontsize=13)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "arquitetura_abordagens.png"), dpi=130)
    plt.close()


# ------------------------------- 5. exemplos em formato largo (para o deck)
def fig_exemplos_deck(nomes=("M-09_reflexo_especular.png", "B-07_desgaste_oclusao.png")):
    """Versao horizontal da figura de exemplos, para slide 16:9."""
    fig, axes = plt.subplots(2, len(nomes), figsize=(17, 7.4),
                             gridspec_kw={"height_ratios": [1, 1.15]})
    for col, nome in enumerate(nomes):
        ax_img, ax_tab = axes[0][col], axes[1][col]
        ax_img.imshow(cv2.cvtColor(cv2.imread(os.path.join(DIR_IMG, nome)), cv2.COLOR_BGR2RGB))
        ax_img.set_title(f"{gab[nome]['codigo']} — {gab[nome]['condicao'].replace('_',' ')}",
                         fontsize=15, fontweight="bold")
        ax_img.axis("off")
        ax_tab.axis("off")
        dados, cores = [], []
        for c, r in zip(CAMPOS, ROT):
            esperado = gab[nome][c]
            linha = [r, esperado]
            cor = ["#f1f5f9", "#f1f5f9"]
            for a in "ABC":
                v = leit[a][nome]["campos"].get(c, "")
                linha.append(v if v else "—")
                cor.append("#dcfce7" if _igual(v, esperado) else
                           ("#fef3c7" if not v else "#fee2e2"))
            dados.append(linha)
            cores.append(cor)
        t = ax_tab.table(cellText=dados, colLabels=["campo", "esperado", "A", "B", "C"],
                         cellColours=cores, loc="center", cellLoc="left",
                         colWidths=[0.16, 0.26, 0.19, 0.19, 0.19])
        t.auto_set_font_size(False)
        t.set_fontsize(11.5)
        t.scale(1, 1.7)
        for j in range(5):
            t[0, j].set_facecolor("#1e293b")
            t[0, j].set_text_props(color="white", fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "exemplos_saidas_deck.png"), dpi=120,
                bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    fig_dataset(); print("dataset_completo.png")
    fig_pipeline_b(); print("pipeline_b_etapas.png")
    fig_exemplos(); print("exemplos_saidas.png")
    fig_arquitetura(); print("arquitetura_abordagens.png")
    fig_exemplos_deck(); print("exemplos_saidas_deck.png")
