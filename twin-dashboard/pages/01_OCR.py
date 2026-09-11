import streamlit as st
import time

st.set_page_config(page_title="Forzy OCR Scanner", layout="wide")


st.markdown("""
   <style>
           [data-testid="stAppViewContainer"] { background-color: #0e1117; color: #c9d1d9; font-family: 'Segoe UI', Tahoma, sans-serif; }
           [data-testid="stHeader"] { background: rgba(0,0,0,0); }
           [data-testid="stSidebar"] { background-color: #161b22 !important; border-right: 1px solid #30363d; }

           h1, h2, h3 { color: #ffffff !important; font-weight: 800; letter-spacing: 2px; text-transform: uppercase; text-shadow: 2px 4px 8px rgba(0,0,0,0.5); }

           [data-testid="stMetric"] { background: #1c2128; border: 1px solid #30363d; border-radius: 10px; padding: 20px; box-shadow: 0 5px 15px rgba(0,0,0,0.3); }
           [data-testid="stMetricValue"] { color: #58a6ff; font-size: 2.8rem; font-weight: bold; }
           [data-testid="stMetricLabel"] { color: #8b949e; letter-spacing: 1px; font-size: 0.95rem; font-weight: bold; }

           .forzy-logo { font-size: clamp(30px, 4vw, 45px); font-weight: 200; color: #ffffff; letter-spacing: 8px; border-bottom: 2px solid #58a6ff; display: inline-block; margin-bottom: 20px; }
           .logo-highlight { color: #58a6ff; font-weight: 900; font-style: italic; }

           .rca-container, .external-panel { background: #1c2128; border: 1px solid #30363d; border-radius: 12px; padding: 20px; margin-top: 15px; }
           .rca-header { color: #ff7b72; font-weight: bold; font-size: 1.1em; border-bottom: 1px solid #30363d; padding-bottom: 10px; margin-bottom: 15px; }
           .rca-node { background: #0d1117; border: 1px solid #30363d; border-radius: 8px; padding: 12px; text-align: center; font-size: 0.9em; font-weight: 500; color: #c9d1d9; }
           .rca-main-node { border-color: #58a6ff; margin: 0 auto 15px auto; width: 100%; }
           .rca-split { display: flex; flex-wrap: wrap; gap: 15px; margin-bottom: 15px; }
           .rca-cause { flex: 1; min-width: 140px; }
           .rca-critical { border-color: #ff7b72; background: rgba(255, 123, 114, 0.1); color: #ff7b72; }
       </style>
""", unsafe_allow_html=True)

st.markdown("## 🧠 REDE NEURAL DE VISÃO (OCR)")

c1, c2 = st.columns([1.5, 1])

with c1:
    st.markdown('<div class="scanner-panel"><div class="scanner-title">MÓDULO DE RECONHECIMENTO HÍBRIDO</div>', unsafe_allow_html=True)

    aba_camera, aba_upload = st.tabs(["📷 Câmera do Sistema", "📁 Upload Manual"])

    foto_processada = None

    with aba_camera:
        st.info("Acesso nativo liberado apenas para conexões seguras (Localhost / HTTPS).")
        foto_cam = st.camera_input("Scanner Ativo", label_visibility="collapsed")
        if foto_cam: foto_processada = foto_cam

    with aba_upload:
        foto_up = st.file_uploader("Injete a matriz de imagem (Placa / QR Code)", type=["png", "jpg", "jpeg"])
        if foto_up: foto_processada = foto_up

    if foto_processada:
        st.success("Matriz capturada. Processando tensores...")
        with st.spinner("Decodificando OCR..."):
            time.sleep(2.5)
            st.info("✅ PADRÃO IDENTIFICADO: Motor WEG W22 15kW (Lote: 2TIAPY-2026)")

    st.markdown('</div>', unsafe_allow_html=True)

with c2:
    st.markdown('<div class="scanner-panel"><div class="scanner-title">🔗 SINCRONIZAÇÃO DE GÊMEO DIGITAL</div>', unsafe_allow_html=True)

    if 'telemetria_global' in st.session_state and st.session_state['telemetria_global']:
        dados = st.session_state['telemetria_global'].get('dados1', {})
        st.write("📡 Enlace com a API estável (coleção Motor_Forzy).")
        st.write(f"**Temperatura do Núcleo:** {dados.get('Temperatura', '--')} °C")
        st.write(f"**Frequência de Vibração:** {dados.get('Velocidade', '--')} mm/s")
        st.button("⚙️ Autenticar Equipamento", use_container_width=True)
    else:
        st.warning("Aguardando stream de dados do servidor principal...")

    st.markdown('</div>', unsafe_allow_html=True)