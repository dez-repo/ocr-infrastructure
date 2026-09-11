"""Detector de anomalias do motor Forzy com XGBoost.

S1 e S2 medem o mesmo motor. Para cada sensor e métrica, um XGBRegressor aprende
a prever a leitura a partir das duas leituras anteriores do próprio sensor e da
leitura atual do outro sensor. Quando a leitura real se afasta do previsto muito
além do erro normal do modelo (score = |real - previsto| / desvio), é anomalia."""

import os
import time

import numpy as np
from fastapi import FastAPI
from pymongo import DESCENDING, MongoClient
import xgboost as xgb

MONGO_URI = os.environ["MONGO_URI"]
MONGO_DB = os.environ["MONGO_DB"]
COLLECTION = os.getenv("MOTOR_FORZY_COLLECTION", "Motor_Forzy")
HISTORY = int(os.getenv("ANOMALY_HISTORY", "600"))
MIN_SAMPLES = int(os.getenv("ANOMALY_MIN_SAMPLES", "30"))
THRESHOLD = float(os.getenv("ANOMALY_THRESHOLD", "4"))
RETRAIN_SECONDS = int(os.getenv("ANOMALY_RETRAIN_SECONDS", "60"))

SENSORS = (1, 2)
METRICS = ("temperatura", "velocidade", "aceleracao")
# Erro mínimo aceito por métrica: evita que um modelo "perfeito" no treino
# transforme qualquer oscilação de sensor em anomalia.
MIN_SPREAD = {"temperatura": 1.0, "velocidade": 0.03, "aceleracao": 0.03}

collection = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)[MONGO_DB][COLLECTION]
app = FastAPI(title="Intelligent Machine Anomaly Detector", version="0.1.0")
_cache = {"trained_at": 0.0, "models": None}


def _is_complete(doc):
    return all(isinstance(doc.get(metric), (int, float)) for metric in METRICS)


def load_series():
    """Últimas leituras de cada sensor, alinhadas pela ordem de chegada."""
    projection = {"_id": 0, "sensor": 1, **{metric: 1 for metric in METRICS}}
    docs = list(
        collection.find({"sensor": {"$in": list(SENSORS)}}, projection)
        .sort("timestamp", DESCENDING)
        .limit(HISTORY * len(SENSORS))
    )[::-1]
    by_sensor = {s: [d for d in docs if d.get("sensor") == s and _is_complete(d)] for s in SENSORS}
    size = min(len(rows) for rows in by_sensor.values())
    series = {s: np.array([[d[m] for m in METRICS] for d in rows[len(rows) - size:]], dtype=float) for s, rows in by_sensor.items()}
    return series, size


def features(own, other):
    """Linha t: leituras t-1 e t-2 do sensor + leitura t do outro sensor."""
    return np.hstack([own[1:-1], own[:-2], other[2:]]), own[2:]


XGB_PARAMS = {"objective": "reg:squarederror", "max_depth": 3, "eta": 0.1, "nthread": 1}
XGB_ROUNDS = 80


def predict(model, X):
    return model.predict(xgb.DMatrix(X))


def train(series):
    models = {}
    for sensor in SENSORS:
        # A leitura mais recente fica fora do treino: é ela que será avaliada.
        X, Y = features(series[sensor][:-1], series[3 - sensor][:-1])
        for index, metric in enumerate(METRICS):
            model = xgb.train(XGB_PARAMS, xgb.DMatrix(X, label=Y[:, index]), num_boost_round=XGB_ROUNDS)
            spread = float(np.std(Y[:, index] - predict(model, X)))
            models[(sensor, metric)] = (model, max(spread, MIN_SPREAD[metric]))
    return models


def current_models(series):
    is_stale = _cache["models"] is None or time.time() - _cache["trained_at"] > RETRAIN_SECONDS
    if is_stale:
        _cache.update(models=train(series), trained_at=time.time())
    return _cache["models"]


def score_latest(series, models):
    findings = []
    for sensor in SENSORS:
        own, other = series[sensor], series[3 - sensor]
        latest = np.hstack([own[-2], own[-3], other[-1]]).reshape(1, -1)
        for index, metric in enumerate(METRICS):
            model, spread = models[(sensor, metric)]
            expected = float(predict(model, latest)[0])
            value = float(own[-1, index])
            findings.append({
                "sensor": sensor,
                "metric": metric,
                "value": value,
                "expected": round(expected, 3),
                "score": round(abs(value - expected) / spread, 2),
            })
    return findings


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/anomaly")
def anomaly():
    series, samples = load_series()

    is_ready = samples >= MIN_SAMPLES
    if not is_ready:
        return {"model": "xgboost", "ready": False, "samples": samples, "threshold": THRESHOLD, "isAnomaly": False, "anomalies": []}

    findings = score_latest(series, current_models(series))
    anomalies = [finding for finding in findings if finding["score"] > THRESHOLD]

    return {
        "model": "xgboost",
        "ready": True,
        "samples": samples,
        "threshold": THRESHOLD,
        "isAnomaly": len(anomalies) > 0,
        "anomalies": anomalies,
    }
