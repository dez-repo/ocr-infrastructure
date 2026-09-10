import streamlit as st

NOME_DA_PAGINA = "Central de Alertas"
URL_FUNDO = "https://images.unsplash.com/photo-1600255821058-c4f89958d700?q=80&w=2070&auto=format&fit=crop"

st.set_page_config(page_title=f"Forzy - {NOME_DA_PAGINA}", layout="wide") 

import streamlit as st

st.set_page_config(page_title="Forzy - Nome da Página", layout="wide")

st.markdown("""
    <style>
        [data-testid="stAppViewContainer"] { background-color: #0e1117; color: #c9d1d9; font-family: 'Segoe UI', Tahoma, sans-serif; }
        [data-testid="stHeader"] { background: rgba(0,0,0,0); }
        [data-testid="stSidebar"] { background-color: #161b22 !important; border-right: 1px solid #30363d; }
        h1, h2, h3 { color: #ffffff !important; font-weight: 800; letter-spacing: 2px; text-transform: uppercase; }
        .glass-panel { background: #1c2128; border: 1px solid #30363d; border-radius: 10px; padding: 25px; margin-top: 20px; }
    </style>
""", unsafe_allow_html=True)

st.markdown(f"## 🏔️ {NOME_DA_PAGINA}")

st.markdown("""
<div class="glass-panel" style="border-color: rgba(255,123,114,0.5);">
    <h4 style="color: #ff7b72; margin-bottom: 15px;">⚠️ Logs de Alertas Críticos</h4>
    <p>Nenhuma nova falha estrutural nas últimas 24 horas. Sistema operando sob observação da IA.</p>
</div>
""", unsafe_allow_html=True)