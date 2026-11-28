"""Sprint 3 - Avaliacao das abordagens no conjunto de teste.

Ver doc/ARCHITECTURE.md secao 6.

Metricas:
  acuracia_campo  = campos corretos / (30 imagens x 7 campos)
  acuracia_imagem = imagens com os 7 campos corretos / 30  (exact match)
  CER             = Levenshtein medio sobre a concatenacao normalizada
Quebras: por condicao de degradacao e por campo.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DIR_RES = os.path.join(BASE, "resultados")
DIR_FIG = os.path.join(DIR_RES, "figs")
os.makedirs(DIR_FIG, exist_ok=True)

CAMPOS = ["codigo", "fabricante", "modelo", "serie", "campo_1", "campo_2", "campo_3"]
ROTULO_CAMPO = {"codigo": "código", "fabricante": "fabricante", "modelo": "modelo",
                "serie": "nº série", "campo_1": "num. 1", "campo_2": "num. 2",
                "campo_3": "num. 3"}
CORES = {"A": "#94a3b8", "B": "#2563eb", "C": "#059669"}
NOMES = {"A": "A — Baseline Sprint 2", "B": "B — Pipeline híbrido",
         "C": "C — LLM multimodal"}


def normaliza(v):
    """Normalizacao do protocolo 6: caixa alta, so alfanumerico + ponto decimal."""
    v = str(v).upper().strip()
    out = "".join(ch for ch in v if ch.isalnum() or ch == ".")
    # 22.0 e 22 sao o mesmo valor fisico
    if out.replace(".", "").isdigit() and "." in out:
        out = out.rstrip("0").rstrip(".")
    return out


def lev(a, b):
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


def avaliar(gabarito, leituras, aid):
    linhas = []
    for nome, gt in gabarito.items():
        pred = leituras.get(nome, {}).get("campos", {})
        acertos = 0
        reg = {"abordagem": aid, "arquivo": nome, "codigo_real": gt["codigo"],
               "tipo": gt["tipo"], "condicao": gt["condicao"],
               "tempo_s": leituras.get(nome, {}).get("tempo_s", float("nan"))}
        cat_gt, cat_pr = "", ""
        vazios = errados = 0
        for c in CAMPOS:
            g, p = normaliza(gt[c]), normaliza(pred.get(c, ""))
            ok = (g == p)
            acertos += ok
            if not ok:
                if p == "":
                    vazios += 1      # abstencao: o sistema assume que nao leu
                else:
                    errados += 1     # valor errado entregue como se fosse certo
            reg[f"ok_{c}"] = int(ok)
            reg[f"pred_{c}"] = pred.get(c, "")
            cat_gt += g
            cat_pr += p
        reg["campos_abstidos"] = vazios
        reg["campos_errados"] = errados
        reg["campos_corretos"] = acertos
        reg["exact_match"] = int(acertos == len(CAMPOS))
        reg["cer"] = round(lev(cat_gt, cat_pr) / max(len(cat_gt), 1), 4)
        linhas.append(reg)
    return pd.DataFrame(linhas)


def main(ids):
    with open(os.path.join(BASE, "dataset", "gabarito.json"), encoding="utf-8") as f:
        gabarito = json.load(f)

    partes = []
    for aid in ids:
        caminho = os.path.join(DIR_RES, f"leituras_{aid}.json")
        if not os.path.exists(caminho):
            print(f"aviso: {caminho} nao encontrado, pulando")
            continue
        with open(caminho, encoding="utf-8") as f:
            partes.append(avaliar(gabarito, json.load(f), aid))
    if not partes:
        sys.exit("nenhuma leitura encontrada")
    det = pd.concat(partes, ignore_index=True)
    det.to_csv(os.path.join(DIR_RES, "detalhado_por_imagem.csv"), index=False)

    n_campos = len(CAMPOS)
    geral = det.groupby("abordagem").agg(
        imagens=("arquivo", "count"),
        campos_corretos=("campos_corretos", "sum"),
        acuracia_campo=("campos_corretos", lambda s: round(s.sum() / (len(s) * n_campos), 4)),
        acuracia_imagem=("exact_match", lambda s: round(s.mean(), 4)),
        cer_medio=("cer", lambda s: round(s.mean(), 4)),
        tempo_medio_s=("tempo_s", lambda s: round(s.mean(), 3)),
    ).reset_index()
    geral.to_csv(os.path.join(DIR_RES, "metricas_geral.csv"), index=False)

    por_cond = (det.groupby(["abordagem", "condicao"])["campos_corretos"]
                .agg(lambda s: round(s.sum() / (len(s) * n_campos), 4))
                .unstack(0))
    por_cond.to_csv(os.path.join(DIR_RES, "metricas_por_condicao.csv"))

    por_campo = pd.DataFrame({
        aid: {c: round(g[f"ok_{c}"].mean(), 4) for c in CAMPOS}
        for aid, g in det.groupby("abordagem")})
    por_campo.to_csv(os.path.join(DIR_RES, "metricas_por_campo.csv"))

    # abstencao x erro: num contexto industrial, entregar um valor errado no
    # cadastro e pior do que assumir que o campo nao foi lido.
    erros = det.groupby("abordagem").agg(
        corretos=("campos_corretos", "sum"),
        abstidos=("campos_abstidos", "sum"),
        errados=("campos_errados", "sum")).reset_index()
    erros["total"] = erros[["corretos", "abstidos", "errados"]].sum(axis=1)
    for c in ("corretos", "abstidos", "errados"):
        erros[f"pct_{c}"] = (erros[c] / erros["total"]).round(4)
    erros.to_csv(os.path.join(DIR_RES, "metricas_erros.csv"), index=False)
    print("\n=== CORRETO x ABSTENÇÃO x ERRO (210 campos por abordagem) ===")
    print(erros.to_string(index=False))

    print("\n=== MÉTRICAS GERAIS ===")
    print(geral.to_string(index=False))
    print("\n=== ACURÁCIA DE CAMPO POR CONDIÇÃO ===")
    print(por_cond.to_string())
    print("\n=== ACURÁCIA POR CAMPO ===")
    print(por_campo.to_string())

    ids_ok = list(geral["abordagem"])

    # fig 1 - comparativo geral
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    x = range(len(ids_ok))
    larg = 0.38
    ax.bar([i - larg / 2 for i in x], geral["acuracia_campo"] * 100, larg,
           label="acurácia de campo", color=[CORES[a] for a in ids_ok])
    ax.bar([i + larg / 2 for i in x], geral["acuracia_imagem"] * 100, larg,
           label="exact match (imagem)", color=[CORES[a] for a in ids_ok], alpha=0.45)
    for i, r in geral.reset_index().iterrows():
        ax.text(i - larg / 2, r["acuracia_campo"] * 100 + 1.5, f"{r['acuracia_campo']*100:.1f}%",
                ha="center", fontsize=9, fontweight="bold")
        ax.text(i + larg / 2, r["acuracia_imagem"] * 100 + 1.5, f"{r['acuracia_imagem']*100:.1f}%",
                ha="center", fontsize=9)
    ax.set_xticks(list(x))
    ax.set_xticklabels([NOMES[a] for a in ids_ok], fontsize=9)
    ax.set_ylabel("%")
    ax.set_ylim(0, 108)
    ax.set_title("Sprint 3 — desempenho no conjunto de teste (30 imagens)")
    import matplotlib.patches as mpatches
    ax.legend(handles=[mpatches.Patch(facecolor="#475569", label="acurácia de campo"),
                       mpatches.Patch(facecolor="#475569", alpha=0.45,
                                      label="exact match (imagem)")],
              fontsize=8, loc="upper left", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "comparativo_geral.png"), dpi=140)
    plt.close()

    # fig 2 - por condicao
    ordem = por_cond.mean(axis=1).sort_values().index
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    pc = por_cond.loc[ordem] * 100
    pc.plot(kind="barh", ax=ax, color=[CORES[a] for a in pc.columns], width=0.78)
    ax.set_xlabel("acurácia de campo (%)")
    ax.set_ylabel("")
    ax.set_xlim(0, 118)
    ax.set_title("Acurácia por condição de degradação")
    ax.legend([NOMES[a] for a in pc.columns], fontsize=8, loc="lower right",
              framealpha=0.95)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.25)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "acuracia_por_condicao.png"), dpi=140)
    plt.close()

    # fig 3 - por campo
    fig, ax = plt.subplots(figsize=(9, 4.2))
    pcamp = (por_campo * 100).rename(index=ROTULO_CAMPO)
    pcamp.plot(kind="bar", ax=ax, color=[CORES[a] for a in pcamp.columns], width=0.78)
    ax.set_ylabel("acurácia (%)")
    ax.set_ylim(0, 105)
    ax.set_title("Acurácia por campo extraído")
    ax.legend([NOMES[a] for a in pcamp.columns], fontsize=8)
    ax.tick_params(axis="x", rotation=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "acuracia_por_campo.png"), dpi=140)
    plt.close()

    fig, ax = plt.subplots(figsize=(8, 3.4))
    e = erros.set_index("abordagem")
    base = [0] * len(e)
    for col, cor, rot in [("corretos", "#059669", "correto"),
                          ("abstidos", "#f59e0b", "abstenção (campo vazio)"),
                          ("errados", "#dc2626", "valor errado entregue")]:
        ax.barh([NOMES[i] for i in e.index], e[col], left=base, color=cor, label=rot)
        for y, (v, b) in enumerate(zip(e[col], base)):
            if v > 6:
                ax.text(b + v / 2, y, str(int(v)), ha="center", va="center",
                        color="white", fontsize=9, fontweight="bold")
        base = [b + v for b, v in zip(base, e[col])]
    ax.set_xlabel("campos (30 imagens × 7 campos = 210)")
    ax.set_xlim(0, 212)
    ax.set_title("Composição das saídas: acerto, abstenção e erro")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.28),
              ncol=3, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig(os.path.join(DIR_FIG, "abstencao_vs_erro.png"), dpi=140,
                bbox_inches="tight")
    plt.close()

    print(f"\nfiguras em {DIR_FIG}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["A", "B", "C"])
