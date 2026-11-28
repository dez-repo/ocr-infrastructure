"""
Sprint 3 - FORZY Digital Twin
Pipeline de inferência híbrida (clássico + QML).

Carrega os artefatos já treinados/persistidos (Sprints 1/2 -> models/*.pkl)
e expõe uma função única `predict(sensor_data, mode)` usada tanto pela API
quanto pelo dashboard.

mode:
  "classico"  -> Random Forest (rápido, produção)
  "quantico"  -> QSVC / VQC via simulador Qiskit (AerSimulator/Statevector)
"""
import json
import time
from pathlib import Path

import joblib
import numpy as np

from qiskit.circuit.library import ZZFeatureMap, RealAmplitudes
from qiskit.primitives import StatevectorSampler
from qiskit_machine_learning.algorithms import VQC
from qiskit_algorithms.optimizers import COBYLA

BASE = Path(__file__).resolve().parent
FEATURES = ["tensao_V", "corrente_A", "temp_C", "rotacao_RPM", "vibracao_mms"]
LABELS_MANUT = {0: "Normal", 1: "Alerta", 2: "Critico"}

_scaler = joblib.load(BASE / "scaler.pkl")
_pca_anom = joblib.load(BASE / "pca_anomalia.pkl")
_rf_anom = joblib.load(BASE / "rf_anomalia.pkl")
_qsvc_anom = joblib.load(BASE / "qsvc_anomalia.pkl")
_rf_maint = joblib.load(BASE / "rf_manutencao.pkl")

with open(BASE / "metrics.json", encoding="utf-8") as f:
    METRICS = json.load(f)

# --- Reconstrução do VQC (pesos treinados foram salvos separadamente, pois
#     o objeto VQC completo não é picklable - ver train_and_export.py) ---
with open(BASE / "vqc_manutencao_config.json", encoding="utf-8") as f:
    _vqc_cfg = json.load(f)
_vqc_weights = np.load(BASE / "vqc_manutencao_weights.npy")

_vqc_maint = VQC(
    feature_map=ZZFeatureMap(feature_dimension=_vqc_cfg["n_qubits"], reps=_vqc_cfg["reps_feature_map"], entanglement="linear"),
    ansatz=RealAmplitudes(_vqc_cfg["n_qubits"], reps=_vqc_cfg["reps_ansatz"]),
    optimizer=COBYLA(maxiter=1),  # não será re-otimizado; pesos vêm do treino salvo
    sampler=StatevectorSampler(),
    initial_point=_vqc_weights,
)
# "warm start" com 1 iteração fake para inicializar estrutura interna, depois força os pesos treinados
_vqc_warm_x = np.zeros((3, _vqc_cfg["n_qubits"]))
_vqc_warm_y = np.array([0, 1, 2])
try:
    _vqc_maint.fit(_vqc_warm_x, _vqc_warm_y)
except Exception:
    pass
_vqc_maint._fit_result.x = _vqc_weights


def _to_array(sensor_data: dict) -> np.ndarray:
    return np.array([[sensor_data[f] for f in FEATURES]])


def predict_anomalia(sensor_data: dict, mode: str = "classico") -> dict:
    """Cenário 1: normal (0) vs anômalo (1)."""
    X = _to_array(sensor_data)
    X_scaled = _scaler.transform(X)
    t0 = time.time()

    if mode == "quantico":
        X_pca = _pca_anom.transform(X_scaled)
        pred = int(_qsvc_anom.predict(X_pca)[0])
        try:
            score = float(_qsvc_anom.decision_function(X_pca)[0])
            confianca = float(1 / (1 + np.exp(-score)))  # sigmoide para pseudo-probabilidade
        except Exception:
            confianca = None
        modelo = "QSVC (quantico - simulador Qiskit)"
    else:
        pred = int(_rf_anom.predict(X_scaled)[0])
        confianca = float(_rf_anom.predict_proba(X_scaled)[0][pred])
        modelo = "Random Forest (classico)"

    latencia_ms = round((time.time() - t0) * 1000, 3)
    return {
        "anomalia": bool(pred),
        "confianca": round(confianca, 4) if confianca is not None else None,
        "modelo_usado": modelo,
        "latencia_ms": latencia_ms,
    }


def predict_manutencao(sensor_data: dict, mode: str = "classico") -> dict:
    """Cenário 2: Normal / Alerta / Critico."""
    X = _to_array(sensor_data)
    X_scaled = _scaler.transform(X)
    t0 = time.time()

    if mode == "quantico":
        pred = int(np.atleast_1d(_vqc_maint.predict(X_scaled))[0])
        confianca = None  # VQC (sampler) não expõe probabilidade calibrada de forma trivial
        modelo = "VQC (quantico - simulador Qiskit)"
    else:
        pred = int(_rf_maint.predict(X_scaled)[0])
        confianca = float(_rf_maint.predict_proba(X_scaled)[0][pred])
        modelo = "Random Forest (classico)"

    latencia_ms = round((time.time() - t0) * 1000, 3)
    return {
        "risco_manutencao": LABELS_MANUT.get(pred, str(pred)),
        "confianca": round(confianca, 4) if confianca is not None else None,
        "modelo_usado": modelo,
        "latencia_ms": latencia_ms,
    }


def predict(sensor_data: dict, mode: str = "classico") -> dict:
    """Inferência híbrida completa: roda os dois cenários e retorna diagnóstico consolidado."""
    anomalia = predict_anomalia(sensor_data, mode)
    manutencao = predict_manutencao(sensor_data, mode)
    return {
        "leitura": sensor_data,
        "modo": mode,
        "anomalia": anomalia,
        "manutencao": manutencao,
    }


if __name__ == "__main__":
    exemplo = {"tensao_V": 219.5, "corrente_A": 8.0, "temp_C": 45.0, "rotacao_RPM": 1750, "vibracao_mms": 1.2}
    print("=== Modo clássico ===")
    print(json.dumps(predict(exemplo, "classico"), indent=2, ensure_ascii=False))
    print("\n=== Modo quântico ===")
    print(json.dumps(predict(exemplo, "quantico"), indent=2, ensure_ascii=False))
