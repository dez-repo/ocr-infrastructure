import streamlit as st

NOME_DA_PAGINA = "Motores e Atuadores"
URL_FUNDO = "https://images.unsplash.com/photo-1527482797697-8795b05a13fe?q=80&w=2070&auto=format&fit=crop"

st.set_page_config(page_title=f"Forzy - {NOME_DA_PAGINA}", layout="wide") 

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

if 'telemetria_global' in st.session_state and st.session_state['telemetria_global']:
    dados = st.session_state['telemetria_global'].get('dados1', {})
    st.markdown(f"""
    <div class="glass-panel">
        <h4 style="color: #3fb950; margin-bottom: 15px;">Módulo de Controle Ativo</h4>
        <p>🌡️ Temperatura do Motor: <span class="highlight">{dados.get('Temperatura', '--')} °C</span></p>
        <p>〰️ Vibração Detectada: <span class="highlight">{dados.get('Velocidade', '--')} mm/s</span></p>
    </div>
    """, unsafe_allow_html=True)
else:
    st.warning("⚠️ Sincronização pendente. Volte na página principal.")