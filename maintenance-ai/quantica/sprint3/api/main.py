"""
Sprint 3 - FORZY Digital Twin
API de predição (FastAPI).

Endpoints:
  GET  /                 -> health check
  GET  /metrics          -> métricas dos modelos (Sprints 1/2, reaproveitadas)
  POST /predict          -> diagnóstico híbrido (anomalia + risco de manutenção)

Rode com:
  uvicorn main:app --reload --port 8000
Depois acesse a doc automática em http://localhost:8000/docs
"""
import sys
from pathlib import Path
from enum import Enum

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

sys.path.append(str(Path(__file__).resolve().parent.parent / "models"))
from inference_pipeline import predict as run_predict, METRICS  # noqa: E402

app = FastAPI(
    title="FORZY Digital Twin - API de Predição (Sprint 3)",
    description="Recebe leituras de sensores de um motor industrial e retorna diagnóstico "
                "de anomalia e risco de manutenção via inferência híbrida (clássica/quântica).",
    version="1.0.0",
)


class Modo(str, Enum):
    classico = "classico"
    quantico = "quantico"


class SensorReading(BaseModel):
    tensao_V: float = Field(..., example=219.5, description="Tensão em Volts")
    corrente_A: float = Field(..., example=8.0, description="Corrente em Amperes")
    temp_C: float = Field(..., example=45.0, description="Temperatura em Celsius")
    rotacao_RPM: float = Field(..., example=1750, description="Rotação em RPM")
    vibracao_mms: float = Field(..., example=1.2, description="Vibração em mm/s")
    modo: Modo = Field(Modo.classico, description="'classico' (produção) ou 'quantico' (simulador Qiskit)")


@app.get("/")
def health():
    return {"status": "ok", "servico": "FORZY Digital Twin - API de Predição"}


@app.get("/metrics")
def metrics():
    """Métricas de referência dos modelos, obtidas nos Sprints 1/2 e reaproveitadas aqui."""
    return METRICS


@app.post("/predict")
def predict(reading: SensorReading):
    """
    Recebe uma leitura de sensores e retorna:
      - anomalia: normal/anômalo + confiança + modelo usado
      - manutencao: risco (Normal/Alerta/Critico) + confiança + modelo usado
    """
    sensor_data = reading.dict(exclude={"modo"})
    try:
        result = run_predict(sensor_data, mode=reading.modo.value)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro na inferência: {e}")
    return result
