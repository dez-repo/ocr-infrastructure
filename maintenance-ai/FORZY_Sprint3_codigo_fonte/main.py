"""
FORZY — API de Detecção de Anomalias (Sprint 3)
=================================================
API FastAPI que serve o Random Forest binário treinado em
`../3-deteccao_anomalias.ipynb` (ver esse notebook para EDA, definição do
baseline, treino e avaliação do modelo). Esta API não treina nada: apenas
carrega o artefato já exportado pelo notebook (`modelo_anomalias.joblib`) e
expõe a mesma lógica de inferência usada em `extensao_anomalia.py`
(Sprint 2/3, tool do agente conversacional), agora também via HTTP.

Como o modelo foi treinado com features de janela móvel (histórico do motor)
mas a API recebe apenas uma leitura pontual, ela é tratada como uma "janela
de tamanho 1" (média = valor atual, desvio = 0, delta = 0) — a mesma
aproximação já documentada em extensao_anomalia.py.
"""
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent
MODELO_PATH = BASE.parent / "modelo_anomalias.joblib"   # exportado pelo 3-deteccao_anomalias.ipynb
RANKING_PATH = BASE / "ranking_motores_anomalia.csv"

app = FastAPI(
    title="FORZY - API de Detecção de Anomalias",
    description="Random Forest binário (Sprint 3): score de anomalia a partir de uma leitura de sensores.",
    version="1.0.0",
)

_pacote = None


def _carregar_pacote() -> dict:
    global _pacote
    if _pacote is None:
        if not MODELO_PATH.exists():
            raise HTTPException(
                status_code=503,
                detail=(
                    f"{MODELO_PATH.name} não encontrado. Rode 3-deteccao_anomalias.ipynb "
                    f"e copie o arquivo gerado para esta pasta."
                ),
            )
        _pacote = joblib.load(MODELO_PATH)
    return _pacote


class Leitura(BaseModel):
    rotacao_rpm: float = Field(..., examples=[1805])
    vibracao_mm_s: float = Field(..., examples=[2.1])
    temperatura_c: float = Field(..., examples=[71.0])
    corrente_a: float = Field(..., examples=[13.2])


def _montar_features(leitura: dict, feature_cols: list, stats: dict) -> pd.DataFrame:
    linha = {}
    for sensor, valor in leitura.items():
        linha[sensor] = valor
        linha[f"{sensor}_media_10"] = valor
        linha[f"{sensor}_media_30"] = valor
        linha[f"{sensor}_std_10"] = 0.0
        linha[f"{sensor}_std_30"] = 0.0
        linha[f"{sensor}_delta"] = 0.0
    linha["potencia_kw"] = stats["potencia_kw_default"]
    linha["ano_instalacao"] = stats["ano_instalacao_default"]
    for col in feature_cols:
        if col.startswith("fab_") or col.startswith("mod_"):
            linha.setdefault(col, 0)
    return pd.DataFrame([linha])[feature_cols]


def avaliar_anomalia_motor(leitura: dict) -> dict:
    pacote = _carregar_pacote()
    modelo = pacote["modelo"]
    feature_cols = pacote["feature_cols"]
    stats = pacote["stats_normais"]

    X = _montar_features(leitura, feature_cols, stats)
    score = float(modelo.predict_proba(X)[0][1])

    if score < 0.3:
        nivel = "baixo"
    elif score < 0.6:
        nivel = "medio"
    elif score < 0.85:
        nivel = "alto"
    else:
        nivel = "critico"

    zscores = {}
    for sensor, valor in leitura.items():
        media = stats["media"][sensor]
        std = stats["std"][sensor] or 1e-6
        zscores[sensor] = round((valor - media) / std, 2)
    sensores_relevantes = sorted(zscores, key=lambda s: -abs(zscores[s]))[:2]

    return {
        "score_anomalia": round(score, 3),
        "nivel_severidade": nivel,
        "sensores_mais_relevantes": sensores_relevantes,
        "zscores": zscores,
        "leitura_recebida": leitura,
        "aviso": (
            "Leitura pontual tratada como janela de tamanho 1 (cold start) — "
            "menos precisa que uma avaliação com histórico real do motor."
        ),
    }


@app.get("/")
def health():
    return {
        "status": "ok",
        "servico": "FORZY - API de Detecção de Anomalias",
        "modelo_carregado": MODELO_PATH.exists(),
    }


@app.post("/anomalia")
def anomalia(leitura: Leitura):
    return avaliar_anomalia_motor(leitura.dict())


@app.get("/ranking")
def ranking():
    """Ranking dos motores de teste por score médio de anomalia (notebook, seção 9)."""
    if not RANKING_PATH.exists():
        raise HTTPException(status_code=404, detail=f"{RANKING_PATH.name} não encontrado nesta pasta.")
    return pd.read_csv(RANKING_PATH).to_dict(orient="records")
