# %% [markdown]
# # Treinamento do Modelo Baseline — Predição de Falhas em Motores
#
# **Sprint 2 — Manutenção Preditiva**
#
# Pipeline: carga → tratamento/features → split por motor (sem vazamento) →
# treino do classificador → avaliação por classe → análise de erros →
# persistência em `modelo_falhas.joblib`.

# %%
import sqlite3
import warnings

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (ConfusionMatrixDisplay, classification_report,
                              confusion_matrix, f1_score)
from sklearn.model_selection import GroupShuffleSplit

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid")
RANDOM_STATE = 42

con = sqlite3.connect("motor.db")
leituras = pd.read_sql("SELECT * FROM leituras", con, parse_dates=["timestamp"])
motores = pd.read_sql("SELECT * FROM motores", con)
tipos_falha = pd.read_sql("SELECT * FROM tipos_falha", con)
con.close()

leituras = leituras.sort_values(["motor_id", "timestamp"]).reset_index(drop=True)
leituras = leituras.merge(motores, on="motor_id", how="left")
print(leituras.shape)
leituras.head()

# %% [markdown]
# ## 1. Tratamento e preparação dos dados
#
# - **Valores ausentes**: a base não apresenta nulos (dados sintéticos
#   completos); o pipeline inclui imputação por segurança/reprodutibilidade
#   em cenários reais.
# - **Codificação categórica**: `fabricante` e `modelo` são codificados via
#   one-hot (poucas categorias).
# - **Features de janela móvel**: para capturar a rampa de deterioração
#   descrita na EDA, criamos médias e desvios móveis (janela de 10 e 30
#   leituras) por motor para cada sensor, além da diferença em relação à
#   leitura anterior (tendência).
# - **Desbalanceamento**: tratado via `class_weight="balanced"` no
#   classificador, em vez de oversampling, para preservar a integridade
#   temporal das séries (SMOTE sobre séries temporais criaria leituras
#   sintéticas fora de ordem).

# %%
sensores = ["rotacao_rpm", "vibracao_mm_s", "temperatura_c", "corrente_a"]

def adicionar_features_janela(df, janelas=(10, 30)):
    df = df.copy()
    for col in sensores:
        for w in janelas:
            grp = df.groupby("motor_id")[col]
            df[f"{col}_media_{w}"] = grp.transform(lambda s: s.rolling(w, min_periods=1).mean())
            df[f"{col}_std_{w}"] = grp.transform(lambda s: s.rolling(w, min_periods=1).std().fillna(0))
        df[f"{col}_delta"] = df.groupby("motor_id")[col].diff().fillna(0)
    return df

leituras_feat = adicionar_features_janela(leituras)
leituras_feat = leituras_feat.fillna(0)  # imputação de segurança (não há NaN esperado aqui)
leituras_feat = pd.get_dummies(leituras_feat, columns=["fabricante", "modelo"], prefix=["fab", "mod"])

feature_cols = [c for c in leituras_feat.columns
                 if c not in ["motor_id", "timestamp", "falha", "falha_nome",
                              "potencia_kw", "ano_instalacao"]]
# manter potencia/ano como features também (atributos do motor)
feature_cols += ["potencia_kw", "ano_instalacao"]
feature_cols = sorted(set(feature_cols))
print(f"Nº de features: {len(feature_cols)}")
print(feature_cols)

# %% [markdown]
# ## 2. Divisão dos dados para treinamento e avaliação
#
# `leituras` é uma série temporal por motor. Um split aleatório por linha
# causaria **vazamento**: leituras vizinhas no tempo (e portanto muito
# parecidas, inclusive dentro da mesma janela de falha) ficariam divididas
# entre treino e teste, inflando artificialmente a métrica.
#
# Estratégia adotada: **group split por `motor_id`** (`GroupShuffleSplit`) —
# motores inteiros vão para treino ou para teste, nunca os dois. Isso testa
# a real capacidade de generalização do modelo para motores nunca vistos,
# que é o cenário de uso real (novo motor entrando em operação).

# %%
gss = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=RANDOM_STATE)
idx_train, idx_test = next(gss.split(leituras_feat, groups=leituras_feat["motor_id"]))

train_df = leituras_feat.iloc[idx_train]
test_df = leituras_feat.iloc[idx_test]

print("Motores treino:", sorted(train_df.motor_id.unique()))
print("Motores teste :", sorted(test_df.motor_id.unique()))
print("\nDistribuição treino:\n", train_df.falha.value_counts(normalize=True).round(3))
print("\nDistribuição teste:\n", test_df.falha.value_counts(normalize=True).round(3))

X_train, y_train = train_df[feature_cols], train_df["falha"]
X_test, y_test = test_df[feature_cols], test_df["falha"]

# %% [markdown]
# ## 3. Treinamento do modelo baseline
#
# **Algoritmo escolhido: Random Forest.** Justificativa:
# - Lida bem com features em escalas diferentes sem normalização prévia;
# - Captura interações não-lineares entre sensores (relevante, já que a
#   assinatura de cada falha envolve combinações de sensores, não limiares
#   isolados);
# - `class_weight="balanced"` ajuda diretamente com o desbalanceamento;
# - Robusto como baseline interpretável (importância de features) antes de
#   evoluir para XGBoost/LightGBM em sprints futuras.
#
# **Principais hiperparâmetros**: `n_estimators=300`, `max_depth=12`,
# `min_samples_leaf=5`, `class_weight="balanced"`, `random_state=42`.

# %%
modelo = RandomForestClassifier(
    n_estimators=300,
    max_depth=12,
    min_samples_leaf=5,
    class_weight="balanced",
    random_state=RANDOM_STATE,
    n_jobs=-1,
)
modelo.fit(X_train, y_train)
print("Treinamento concluído.")

# %% [markdown]
# ## 4. Avaliação do desempenho do modelo

# %%
y_pred = modelo.predict(X_test)
nomes_classes = [tipos_falha.set_index("codigo").loc[c, "nome"] for c in sorted(y_test.unique())]

print(classification_report(y_test, y_pred, target_names=nomes_classes, digits=3))

f1_macro = f1_score(y_test, y_pred, average="macro")
f1_weighted = f1_score(y_test, y_pred, average="weighted")
print(f"F1-macro: {f1_macro:.3f} | F1-weighted: {f1_weighted:.3f}")

cm = confusion_matrix(y_test, y_pred)
fig, ax = plt.subplots(figsize=(6, 5))
ConfusionMatrixDisplay(cm, display_labels=nomes_classes).plot(ax=ax, cmap="Blues", colorbar=False)
plt.title("Matriz de confusão — conjunto de teste (motores não vistos)")
plt.xticks(rotation=20)
plt.tight_layout()
plt.savefig("figs_treinamento/matriz_confusao.png", dpi=120)
plt.show()

# %% [markdown]
# **Interpretação:** a acurácia global tende a ser dominada pela classe
# Normal (majoritária); por isso o foco da avaliação deve estar em
# precisão/recall/F1 das três classes minoritárias de falha — é nelas que a
# manutenção preditiva realmente entrega valor (detectar a falha incipiente
# antes da parada). Erros de recall nessas classes (falsos negativos) são
# os mais custosos no negócio, pois significam falhas não antecipadas.

# %% [markdown]
# ## 5. Análise dos erros do modelo
#
# Investigamos se os erros se concentram em alguma classe, em motores
# específicos, ou no início das janelas de falha (onde a rampa ainda é
# leve e o padrão de falha está menos consolidado).

# %%
erros_df = test_df.copy()
erros_df["pred"] = y_pred
erros_df["acertou"] = erros_df["falha"] == erros_df["pred"]

print("Taxa de erro por classe real:")
print(erros_df.groupby("falha")["acertou"].apply(lambda s: 1 - s.mean()).round(3))

print("\nTaxa de erro por motor (apenas motores de teste, top 5 piores):")
print(erros_df.groupby("motor_id")["acertou"].apply(lambda s: 1 - s.mean()).sort_values(ascending=False).head())

# posição relativa dentro da janela de falha (0 = início da falha)
def posicao_na_janela(df):
    df = df.sort_values("timestamp").copy()
    df["pos_na_janela"] = df.groupby((df["falha"] != df["falha"].shift()).cumsum()).cumcount()
    return df

erros_df = erros_df.groupby("motor_id", group_keys=False).apply(posicao_na_janela)
erros_falha = erros_df[erros_df.falha > 0]

fig, ax = plt.subplots(figsize=(7, 4.5))
sns.histplot(data=erros_falha, x="pos_na_janela", hue="acertou", bins=20, multiple="stack", ax=ax)
ax.set_xlim(0, 60)
ax.set_title("Erros vs. posição dentro da janela de falha (leituras de falha apenas)")
ax.set_xlabel("Nº de leituras desde o início da janela de falha")
plt.tight_layout()
plt.savefig("figs_treinamento/erros_inicio_janela.png", dpi=120)
plt.show()

# %% [markdown]
# **Interpretação esperada/observada:** os erros tendem a se concentrar (i)
# na classe Desbalanceamento e/ou Falha mecânica, que têm menos exemplos de
# treino, e (ii) nas primeiras leituras de cada janela de falha, quando a
# rampa ainda não se afastou claramente do padrão normal — confirmando a
# hipótese da EDA de que o início da deterioração é o ponto mais difícil de
# detectar. Isso orienta as melhorias da próxima sprint: enriquecer features
# de tendência de curtíssimo prazo e considerar modelos sequenciais (ex.:
# LSTM, ou threshold adaptativo sobre a derivada dos sensores) para captar
# o início da rampa mais precocemente.

# %% [markdown]
# ## 6. Persistência do modelo

# %%
import os
os.makedirs("artefatos", exist_ok=True)

# Estatísticas da operação normal (classe 0), usadas pelo agente conversacional
# para (a) preencher valores padrão de atributos do motor que não vêm do chat
# (fabricante, modelo, potência, ano) e (b) explicar quais sensores mais se
# desviam do normal numa leitura pontual (z-score).
stats_normais = {
    "media": leituras[leituras.falha == 0][sensores].mean().to_dict(),
    "std": leituras[leituras.falha == 0][sensores].std().to_dict(),
    "potencia_kw_default": float(leituras["potencia_kw"].mean()),
    "ano_instalacao_default": int(leituras["ano_instalacao"].median()),
}

joblib.dump({
    "modelo": modelo,
    "feature_cols": feature_cols,
    "mapa_falha": dict(zip(tipos_falha.codigo, tipos_falha.nome)),
    "stats_normais": stats_normais,
}, "modelo_falhas.joblib")
print("Modelo salvo em modelo_falhas.joblib")

# sanity check de reload
pacote = joblib.load("modelo_falhas.joblib")
print("Reload OK. Features esperadas:", len(pacote["feature_cols"]))
