"""
Sprint 3 - FORZY Digital Twin
Treina/serializa os modelos usados no serviço de inferência híbrido.

Reaproveita EXATAMENTE a abordagem validada nos Sprints 1 e 2:
  - Cenário 1 (detecção de anomalia):   Random Forest (baseline)  +  QSVC (ZZFeatureMap, 3 qubits)
  - Cenário 2 (predição de manutenção): Random Forest (baseline)  +  VQC  (ZZFeatureMap + RealAmplitudes)

O Sprint 3 não retreina do zero: apenas persiste os artefatos (modelo + scaler + PCA)
para que o pipeline de inferência e a API possam carregá-los sem re-executar notebooks.
"""
import json
import time
import warnings
import joblib
import numpy as np
import pandas as pd
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

from qiskit.circuit.library import ZZFeatureMap, RealAmplitudes
from qiskit.primitives import StatevectorSampler
from qiskit_machine_learning.algorithms import QSVC, VQC
from qiskit_machine_learning.kernels import FidelityQuantumKernel
from qiskit_algorithms.optimizers import COBYLA

warnings.filterwarnings("ignore")

SEED = 42
np.random.seed(SEED)

BASE = Path(__file__).resolve().parent
DATA_PATH = BASE.parent / "data" / "monitoramento_motor_industrial.csv"
OUT = BASE
OUT.mkdir(exist_ok=True)

FEATURES = ["tensao_V", "corrente_A", "temp_C", "rotacao_RPM", "vibracao_mms"]

print(f"[1/6] Carregando dataset: {DATA_PATH}")
df = pd.read_csv(DATA_PATH)
print(df.shape, df["urgencia_manut"].value_counts().to_dict())

X = df[FEATURES].values
y_anom = df["status_anomalia"].values
status_map = {"Normal": 0, "Alerta": 1, "Warning": 1, "Critico": 2, "Crítico": 2}
y_maint = df["urgencia_manut"].map(status_map).values
valid = ~pd.isna(y_maint)
X_maint, y_maint = X[valid], y_maint[valid].astype(int)

metrics = {}

# ---------------------------------------------------------------
# Scaler global (usado tanto pelos modelos clássicos quanto quânticos
# -> garante consistência treino/inferência, conforme orientação técnica)
# ---------------------------------------------------------------
scaler = MinMaxScaler((-1, 1))
X_scaled = scaler.fit_transform(X)
joblib.dump(scaler, OUT / "scaler.pkl")

# =================================================================
# CENÁRIO 1 - DETECÇÃO DE ANOMALIA
# =================================================================
print("\n[2/6] Cenário 1 - Random Forest (baseline clássico)")
Xtr, Xte, ytr, yte = train_test_split(X_scaled, y_anom, test_size=0.3, random_state=SEED, stratify=y_anom)

t0 = time.time()
rf_anom = RandomForestClassifier(n_estimators=200, random_state=SEED)
rf_anom.fit(Xtr, ytr)
t_rf_anom = time.time() - t0
pred = rf_anom.predict(Xte)
proba = rf_anom.predict_proba(Xte)[:, 1]
metrics["rf_anomalia"] = {
    "acuracia": round(accuracy_score(yte, pred), 4),
    "f1_macro": round(f1_score(yte, pred, average="macro"), 4),
    "auc_roc": round(roc_auc_score(yte, proba), 4),
    "tempo_treino_s": round(t_rf_anom, 3),
    "n_treino": len(Xtr),
}
joblib.dump(rf_anom, OUT / "rf_anomalia.pkl")
print(metrics["rf_anomalia"])

print("\n[3/6] Cenário 1 - QSVC (quântico, ZZFeatureMap, 3 qubits)")
n_qubits_qsvc = 3
pca_anom = PCA(n_components=n_qubits_qsvc, random_state=SEED)
Xtr_pca = pca_anom.fit_transform(Xtr)
Xte_pca = pca_anom.transform(Xte)
joblib.dump(pca_anom, OUT / "pca_anomalia.pkl")

# Restrição de escala do simulador (mesma usada nos Sprints 1/2): amostra reduzida e estratificada
MAX_TRAIN_Q = 60
if len(Xtr_pca) > MAX_TRAIN_Q:
    Xtr_pca_q, _, ytr_q, _ = train_test_split(
        Xtr_pca, ytr, train_size=MAX_TRAIN_Q, random_state=SEED, stratify=ytr
    )
else:
    Xtr_pca_q, ytr_q = Xtr_pca, ytr

feature_map_q = ZZFeatureMap(feature_dimension=n_qubits_qsvc, reps=2, entanglement="linear")
kernel = FidelityQuantumKernel(feature_map=feature_map_q)
qsvc = QSVC(quantum_kernel=kernel)

t0 = time.time()
qsvc.fit(Xtr_pca_q, ytr_q)
t_qsvc = time.time() - t0

# Teste também reduzido (custo O(n*m) do kernel de fidelidade)
MAX_TEST_Q = 60
if len(Xte_pca) > MAX_TEST_Q:
    Xte_pca_q, _, yte_q, _ = train_test_split(
        Xte_pca, yte, train_size=MAX_TEST_Q, random_state=SEED, stratify=yte
    )
else:
    Xte_pca_q, yte_q = Xte_pca, yte

pred_q = qsvc.predict(Xte_pca_q)
try:
    auc_q = roc_auc_score(yte_q, qsvc.decision_function(Xte_pca_q))
except Exception:
    auc_q = float("nan")

metrics["qsvc_anomalia"] = {
    "acuracia": round(accuracy_score(yte_q, pred_q), 4),
    "f1_macro": round(f1_score(yte_q, pred_q, average="macro"), 4),
    "auc_roc": round(float(auc_q), 4) if auc_q == auc_q else None,
    "tempo_treino_s": round(t_qsvc, 3),
    "n_treino": len(Xtr_pca_q),
    "n_qubits": n_qubits_qsvc,
}
joblib.dump(qsvc, OUT / "qsvc_anomalia.pkl")
print(metrics["qsvc_anomalia"])

# =================================================================
# CENÁRIO 2 - PREDIÇÃO DE MANUTENÇÃO (3 classes)
# =================================================================
print("\n[4/6] Cenário 2 - Random Forest (baseline clássico)")
X_maint_scaled = scaler.transform(X_maint)
Xtr_m, Xte_m, ytr_m, yte_m = train_test_split(
    X_maint_scaled, y_maint, test_size=0.3, random_state=SEED, stratify=y_maint
)

t0 = time.time()
rf_maint = RandomForestClassifier(n_estimators=200, random_state=SEED)
rf_maint.fit(Xtr_m, ytr_m)
t_rf_maint = time.time() - t0
pred_m = rf_maint.predict(Xte_m)
metrics["rf_manutencao"] = {
    "acuracia": round(accuracy_score(yte_m, pred_m), 4),
    "f1_macro": round(f1_score(yte_m, pred_m, average="macro"), 4),
    "tempo_treino_s": round(t_rf_maint, 3),
    "n_treino": len(Xtr_m),
}
joblib.dump(rf_maint, OUT / "rf_manutencao.pkl")
print(metrics["rf_manutencao"])

print("\n[5/6] Cenário 2 - VQC (quântico, ZZFeatureMap + RealAmplitudes)")
MAX_TRAIN_VQC = 60
if len(Xtr_m) > MAX_TRAIN_VQC:
    Xtr_m_q, _, ytr_m_q, _ = train_test_split(
        Xtr_m, ytr_m, train_size=MAX_TRAIN_VQC, random_state=SEED, stratify=ytr_m
    )
else:
    Xtr_m_q, ytr_m_q = Xtr_m, ytr_m

n_dim = X_maint_scaled.shape[1]
feature_map_vqc = ZZFeatureMap(feature_dimension=n_dim, reps=1, entanglement="linear")
ansatz_vqc = RealAmplitudes(n_dim, reps=1)
optimizer_vqc = COBYLA(maxiter=60)

vqc = VQC(
    feature_map=feature_map_vqc,
    ansatz=ansatz_vqc,
    optimizer=optimizer_vqc,
    sampler=StatevectorSampler(),
)

t0 = time.time()
vqc.fit(Xtr_m_q, ytr_m_q)
t_vqc = time.time() - t0

MAX_TEST_VQC = 60
if len(Xte_m) > MAX_TEST_VQC:
    Xte_m_q, _, yte_m_q, _ = train_test_split(
        Xte_m, yte_m, train_size=MAX_TEST_VQC, random_state=SEED, stratify=yte_m
    )
else:
    Xte_m_q, yte_m_q = Xte_m, yte_m

pred_vqc = vqc.predict(Xte_m_q)
metrics["vqc_manutencao"] = {
    "acuracia": round(accuracy_score(yte_m_q, pred_vqc), 4),
    "f1_macro": round(f1_score(yte_m_q, pred_vqc, average="macro"), 4),
    "tempo_treino_s": round(t_vqc, 3),
    "n_treino": len(Xtr_m_q),
    "n_qubits": n_dim,
}
# VQC não é picklable diretamente (funções locais no NeuralNetworkClassifier).
# Persistimos apenas os pesos treinados + hiperparâmetros; o objeto VQC é
# reconstruído no momento da inferência (ver inference_pipeline.py).
np.save(OUT / "vqc_manutencao_weights.npy", vqc.weights)
with open(OUT / "vqc_manutencao_config.json", "w", encoding="utf-8") as f:
    json.dump({"n_qubits": n_dim, "reps_feature_map": 1, "reps_ansatz": 1}, f)
print(metrics["vqc_manutencao"])

print("\n[6/6] Salvando metadados/métricas em models/metrics.json")
with open(OUT / "metrics.json", "w", encoding="utf-8") as f:
    json.dump(metrics, f, ensure_ascii=False, indent=2)

print("\nConcluído. Artefatos salvos em:", OUT)
for p in sorted(OUT.glob("*.pkl")):
    print(" -", p.name)
