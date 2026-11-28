# %% [markdown]
# # Análise Exploratória de Dados — Sensores de Motores Industriais
#
# **Sprint 2 — Manutenção Preditiva**
#
# Este notebook explora a base `motor.db` (20 motores, 1.500 leituras cada,
# 30.000 linhas) para avaliar se as variáveis de sensor (rotação, vibração,
# temperatura, corrente) carregam sinal suficiente para antecipar falhas.
#
# Estrutura:
# 1. Carga dos dados
# 2. Distribuição da variável-alvo
# 3. Distribuição dos sensores por classe de falha
# 4. Outliers
# 5. Evolução temporal nas janelas de falha (rampa)
# 6. Correlação entre sensores

# %%
import sqlite3
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid")
pd.set_option("display.max_columns", None)

con = sqlite3.connect("motor.db")
leituras = pd.read_sql("SELECT * FROM leituras", con, parse_dates=["timestamp"])
motores = pd.read_sql("SELECT * FROM motores", con)
tipos_falha = pd.read_sql("SELECT * FROM tipos_falha", con)
con.close()

mapa_falha = dict(zip(tipos_falha.codigo, tipos_falha.nome))
leituras["falha_nome"] = leituras["falha"].map(mapa_falha)

leituras = leituras.merge(motores, on="motor_id", how="left")

print(f"leituras: {leituras.shape}")
print(f"motores: {motores.shape}")
leituras.head()

# %% [markdown]
# ## 1. Distribuição da variável-alvo
#
# A variável `falha` é fortemente desbalanceada: a classe Normal domina o
# dataset, e as três classes de falha juntas representam pouco mais de 12%
# das leituras. Isso é esperado em manutenção preditiva — falhas são eventos
# raros por natureza — e exige tratamento específico (métricas por classe,
# balanceamento) nas etapas seguintes.

# %%
contagem = leituras["falha_nome"].value_counts()
percentual = (contagem / len(leituras) * 100).round(2)
resumo_target = pd.DataFrame({"contagem": contagem, "percentual_%": percentual})
print(resumo_target)

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
order = tipos_falha.sort_values("codigo")["nome"]
sns.countplot(data=leituras, x="falha_nome", order=order, ax=axes[0], palette="viridis")
axes[0].set_title("Contagem por classe de falha")
axes[0].set_xlabel("")
axes[0].tick_params(axis="x", rotation=20)

axes[1].pie(contagem.reindex(order), labels=order, autopct="%1.1f%%", startangle=90,
            colors=sns.color_palette("viridis", 4))
axes[1].set_title("Proporção das classes")
plt.tight_layout()
plt.savefig("figs_eda/01_distribuicao_target.png", dpi=120)
plt.show()

# %% [markdown]
# **Interpretação:** ~87,6% das leituras são de operação normal. Entre as
# falhas, o superaquecimento (5,7%) é o mais comum, seguido por
# desbalanceamento (4,0%) e falha mecânica (2,6%) — a classe mais rara e,
# tipicamente, a mais crítica para a planta (associada a paradas não
# planejadas).

# %% [markdown]
# ## 2. Distribuição dos sensores por classe de falha
#
# Para cada sensor, comparamos a distribuição condicionada à classe de
# falha. O objetivo é verificar se cada tipo de falha deixa uma "assinatura"
# diferenciada nos sensores.

# %%
sensores = ["rotacao_rpm", "vibracao_mm_s", "temperatura_c", "corrente_a"]
fig, axes = plt.subplots(2, 2, figsize=(13, 9))
for ax, col in zip(axes.flatten(), sensores):
    sns.boxplot(data=leituras, x="falha_nome", y=col, order=order, ax=ax, palette="viridis")
    ax.set_title(col)
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=20)
plt.tight_layout()
plt.savefig("figs_eda/02_sensores_por_classe.png", dpi=120)
plt.show()

print(leituras.groupby("falha_nome")[sensores].mean().round(2))

# %% [markdown]
# **Interpretação:**
# - **Desbalanceamento**: vibração nitidamente mais alta e dispersa, com
#   rotação mais instável (maior variância) — consistente com o
#   comportamento físico de um rotor desbalanceado.
# - **Superaquecimento**: temperatura e corrente elevadas simultaneamente,
#   enquanto rotação e vibração permanecem próximas do padrão normal — o
#   aumento conjunto de temperatura e corrente é a assinatura clássica de
#   sobrecarga térmica.
# - **Falha mecânica**: queda de rotação combinada com vibração e corrente
#   altas — padrão compatível com atrito/dano mecânico interno, que ao
#   mesmo tempo dificulta o giro (rotação cai) e aumenta a vibração e o
#   consumo de corrente.
#
# Essa separação por sensor já indica que as variáveis carregam sinal
# discriminativo relevante para um classificador.

# %% [markdown]
# ## 3. Outliers
#
# Usamos o critério de IQR (1,5×) por sensor para quantificar valores
# extremos, segmentando por classe.

# %%
def conta_outliers_iqr(serie):
    q1, q3 = serie.quantile([0.25, 0.75])
    iqr = q3 - q1
    lim_inf, lim_sup = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return ((serie < lim_inf) | (serie > lim_sup)).sum()

outliers = leituras.groupby("falha_nome")[sensores].agg(conta_outliers_iqr)
print(outliers)

fig, ax = plt.subplots(figsize=(8, 4.5))
outliers.reindex(order).plot(kind="bar", ax=ax)
ax.set_title("Nº de outliers (IQR) por sensor e classe")
ax.tick_params(axis="x", rotation=20)
plt.tight_layout()
plt.savefig("figs_eda/03_outliers.png", dpi=120)
plt.show()

# %% [markdown]
# **Interpretação:** a maior parte dos "outliers" por IQR concentra-se
# justamente nas classes de falha — o que é esperado, pois os valores de
# falha são estatisticamente extremos em relação à operação normal. Isso
# reforça que outliers nesta base não são necessariamente ruído a remover,
# mas sinal de evento real; a estratégia de tratamento deve preservar essas
# observações.

# %% [markdown]
# ## 4. Evolução temporal nas janelas de falha (rampa progressiva)
#
# Olhamos a série temporal de um motor específico ao redor de uma janela de
# falha, para visualizar a transição gradual (rampa) entre o estado normal
# e o estado de falha — conforme descrito em `BANCO.md`.

# %%
def plot_janela_falha(motor_id, ax_set):
    sub = leituras[leituras.motor_id == motor_id].sort_values("timestamp").reset_index(drop=True)
    idx_falha = sub.index[sub.falha > 0]
    if len(idx_falha) == 0:
        return None
    ini, fim = idx_falha.min(), idx_falha.max()
    janela = sub.iloc[max(0, ini - 60): min(len(sub), fim + 30)]
    tipo = sub.loc[ini, "falha_nome"]
    for ax, col in zip(ax_set, sensores):
        ax.plot(janela["timestamp"], janela[col])
        ax.axvspan(sub.loc[ini, "timestamp"], sub.loc[fim, "timestamp"], color="red", alpha=0.12)
        ax.set_title(f"{col} — motor {motor_id} ({tipo})", fontsize=9)
        ax.tick_params(axis="x", rotation=30, labelsize=7)
    return tipo

motores_exemplo = []
for codigo_falha in [1, 2, 3]:
    candidatos = leituras[leituras.falha == codigo_falha]["motor_id"].unique()
    if len(candidatos):
        motores_exemplo.append(candidatos[0])

fig, axes = plt.subplots(len(motores_exemplo), 4, figsize=(16, 3.2 * len(motores_exemplo)))
for row, motor_id in enumerate(motores_exemplo):
    plot_janela_falha(motor_id, axes[row])
plt.tight_layout()
plt.savefig("figs_eda/04_rampa_temporal.png", dpi=120)
plt.show()

# %% [markdown]
# **Interpretação:** a área sombreada marca a janela rotulada como falha.
# Em todos os casos observa-se uma transição **gradual** nos minutos
# anteriores ao início da janela — os sensores relevantes para cada tipo de
# falha começam a se afastar do padrão normal antes de estabilizarem no
# nível característico da falha. Isso confirma a "rampa progressiva"
# descrita no problema e sugere que features de janela móvel (médias,
# desvios e tendência recentes) podem ajudar o modelo a capturar o início
# da deterioração, antes mesmo do rótulo de falha ser atribuído.

# %% [markdown]
# ## 5. Correlação entre sensores

# %%
corr = leituras[sensores].corr()
fig, ax = plt.subplots(figsize=(6, 5))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax)
ax.set_title("Correlação entre sensores (toda a base)")
plt.tight_layout()
plt.savefig("figs_eda/05_correlacao.png", dpi=120)
plt.show()

print(corr.round(2))

# %% [markdown]
# **Interpretação:** considerando toda a base (predominantemente normal),
# as correlações lineares entre sensores são relativamente baixas — o que é
# esperado, já que em operação normal os sensores variam de forma
# majoritariamente independente. A correlação relevante para o diagnóstico
# aparece **condicionada à classe de falha** (seção 2): por exemplo,
# temperatura e corrente sobem juntas especificamente durante episódios de
# superaquecimento. Isso reforça que o modelo deve aprender padrões
# conjuntos e não-lineares entre os sensores, e não apenas limiares
# individuais.

# %% [markdown]
# ## Conclusão da EDA
#
# - O target é desbalanceado (~87,6% Normal); recall por classe será a
#   métrica mais relevante.
# - Cada tipo de falha tem assinatura própria nos sensores, o que sustenta
#   a viabilidade de um classificador supervisionado.
# - Falhas se manifestam como janelas contínuas por motor, precedidas por
#   uma rampa — o que motiva tanto a divisão por `motor_id`/tempo (evitar
#   vazamento) quanto a criação de features de janela móvel no próximo
#   notebook (`treinamento.ipynb`).
