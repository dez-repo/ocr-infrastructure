"""
Sprint 3 - FORZY Digital Twin
Dashboard de monitoramento (Streamlit).

Consome a API (via requests) e apresenta o estado do equipamento em
tempo quase real: indicadores dos sensores, alerta de anomalia,
risco de manutenção e histórico.

Rode com:
  streamlit run app.py
(Requer a API rodando em http://localhost:8000 - ver api/main.py)
"""
import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent.parent / "models"))
from inference_pipeline import predict as run_predict  # noqa: E402

st.set_page_config(page_title="FORZY Digital Twin", page_icon="⚙️", layout="wide")

if "historico" not in st.session_state:
    st.session_state.historico = []

st.title("⚙️ FORZY — Digital Twin do Motor Industrial")
st.caption("Sprint 3 · Monitoramento em tempo quase real com inferência híbrida (clássico + QML)")

with st.sidebar:
    st.header("Leitura de sensores")
    tensao = st.slider("Tensão (V)", 190.0, 250.0, 219.5)
    corrente = st.slider("Corrente (A)", 5.0, 15.0, 8.0)
    temp = st.slider("Temperatura (°C)", 20.0, 90.0, 45.0)
    rotacao = st.slider("Rotação (RPM)", 1000.0, 2200.0, 1750.0)
    vibracao = st.slider("Vibração (mm/s)", 0.0, 6.0, 1.2)
    modo = st.radio("Modelo de inferência", ["classico", "quantico"], horizontal=True,
                     help="'classico' = Random Forest (produção) · 'quantico' = QSVC/VQC via simulador Qiskit")
    executar = st.button("🔍 Rodar diagnóstico", use_container_width=True)

    st.divider()
    st.subheader("Simular ciclo (histórico)")
    n_leituras = st.number_input("Nº de leituras simuladas", 5, 100, 20)
    simular = st.button("▶️ Simular leituras", use_container_width=True)

col1, col2, col3 = st.columns(3)

if executar:
    leitura = {
        "tensao_V": tensao, "corrente_A": corrente, "temp_C": temp,
        "rotacao_RPM": rotacao, "vibracao_mms": vibracao,
    }
    with st.spinner("Executando inferência..."):
        resultado = run_predict(leitura, mode=modo)
    st.session_state["ultimo"] = resultado
    st.session_state.historico.append({
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        **leitura,
        "anomalia": resultado["anomalia"]["anomalia"],
        "risco": resultado["manutencao"]["risco_manutencao"],
        "modo": modo,
    })

if simular:
    rng = np.random.default_rng()
    for i in range(int(n_leituras)):
        anomalo = rng.random() < 0.15
        leitura = {
            "tensao_V": float(rng.normal(219.5 if not anomalo else 205, 2)),
            "corrente_A": float(rng.normal(8.0 if not anomalo else 11, 0.5)),
            "temp_C": float(rng.normal(45 if not anomalo else 78, 3)),
            "rotacao_RPM": float(rng.normal(1750 if not anomalo else 1450, 20)),
            "vibracao_mms": float(rng.normal(1.2 if not anomalo else 4.2, 0.3)),
        }
        resultado = run_predict(leitura, mode="classico")
        st.session_state.historico.append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            **leitura,
            "anomalia": resultado["anomalia"]["anomalia"],
            "risco": resultado["manutencao"]["risco_manutencao"],
            "modo": "classico",
        })
    st.session_state["ultimo"] = resultado

ultimo = st.session_state.get("ultimo")

with col1:
    st.metric("Status do equipamento",
              "🔴 ANÔMALO" if ultimo and ultimo["anomalia"]["anomalia"] else "🟢 NORMAL" if ultimo else "—")
with col2:
    st.metric("Risco de manutenção", ultimo["manutencao"]["risco_manutencao"] if ultimo else "—")
with col3:
    st.metric("Modelo usado", ultimo["anomalia"]["modelo_usado"] if ultimo else "—")

if ultimo:
    with st.expander("Ver diagnóstico completo (JSON da API)"):
        st.json(ultimo)

st.subheader("Histórico de leituras")
if st.session_state.historico:
    df_hist = pd.DataFrame(st.session_state.historico)
    st.dataframe(df_hist, use_container_width=True, hide_index=True)

    tabs = st.tabs(["Temperatura", "Vibração", "Corrente", "Rotação"])
    with tabs[0]:
        st.line_chart(df_hist.set_index("timestamp")["temp_C"])
    with tabs[1]:
        st.line_chart(df_hist.set_index("timestamp")["vibracao_mms"])
    with tabs[2]:
        st.line_chart(df_hist.set_index("timestamp")["corrente_A"])
    with tabs[3]:
        st.line_chart(df_hist.set_index("timestamp")["rotacao_RPM"])

    n_alertas = int(df_hist["anomalia"].sum())
    if n_alertas:
        st.warning(f"⚠️ {n_alertas} leitura(s) com anomalia detectada no histórico atual.")
else:
    st.info("Nenhuma leitura ainda. Use a barra lateral para rodar um diagnóstico ou simular um ciclo.")
