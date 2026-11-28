import os

import numpy as np

# O módulo cria o cliente Mongo ao importar (sem conectar): basta um URI qualquer.
os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGO_DB", "test")

from app.main import THRESHOLD, score_latest, train  # noqa: E402


def _motor_series(seed=7, size=120):
    rng = np.random.default_rng(seed)
    base = np.column_stack([
        32 + rng.normal(0, 0.4, size),
        0.06 + rng.normal(0, 0.005, size),
        np.abs(rng.normal(0, 0.005, size)),
    ])
    # S1 e S2 medem o mesmo motor; S2 lê ~1 °C acima.
    return {1: base.copy(), 2: base + [1, 0, 0]}


def _anomalies(series, models):
    return [finding for finding in score_latest(series, models) if finding["score"] > THRESHOLD]


def test_normal_reading_is_not_flagged():
    series = _motor_series()
    assert _anomalies(series, train(series)) == []


def test_temperature_spike_on_one_sensor_is_flagged():
    series = _motor_series()
    models = train(series)
    series[2][-1, 0] = 45

    anomalies = _anomalies(series, models)

    assert [(a["sensor"], a["metric"]) for a in anomalies] == [(2, "temperatura")]
