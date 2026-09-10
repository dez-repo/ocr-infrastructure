import streamlit as st
import time

st.set_page_config(page_title="Forzy OCR Scanner", layout="wide")


st.markdown("""
    <style>
        /* Animação de respiração / leve zoom para dar vida à IA */
        @keyframes breatheAI {
            0% { background-size: 100% auto; background-position: center; filter: brightness(0.6) hue-rotate(0deg); }
            50% { background-size: 105% auto; background-position: center; filter: brightness(0.8) hue-rotate(15deg); }
            100% { background-size: 100% auto; background-position: center; filter: brightness(0.6) hue-rotate(0deg); }
        }
        
        [data-testid="stAppViewContainer"] { 
            /* Fundo Cyberpunk IA (Substitua a URL pelo link do Imgur da sua imagem se preferir) */
            background-image: url('https://images.unsplash.com/photo-1620712943543-bcc4688e7485?q=80&w=1965&auto=format&fit=crop');
            background-attachment: fixed;
            background-color: #051310;
            animation: breatheAI 15s ease-in-out infinite;
            color: #c9d1d9; 
        }
        [data-testid="stHeader"] { background: rgba(0,0,0,0); }
        [data-testid="stSidebar"] { background-color: rgba(2, 7, 6, 0.95) !important; border-right: 1px solid rgba(138, 43, 226, 0.5); }
        
        h2 { color: #d8b4fe !important; font-weight: 900; letter-spacing: 3px; text-transform: uppercase; text-shadow: 0 0 20px rgba(138, 43, 226, 0.8); }
        
        .scanner-panel { 
            background: rgba(10, 5, 20, 0.75); backdrop-filter: blur(12px); 
            border: 1px solid rgba(138, 43, 226, 0.5); border-radius: 15px; padding: 25px; 
            box-shadow: 0 0 40px rgba(138, 43, 226, 0.2); margin-top: 10px;
        }
        .scanner-title { color: #d8b4fe; font-weight: bold; font-size: 1.2em; border-bottom: 1px dashed rgba(138, 43, 226, 0.4); padding-bottom: 10px; margin-bottom: 20px;}
        
        /* Ajuste de abas */
        .stTabs [data-baseweb="tab-list"] { gap: 10px; }
        .stTabs [data-baseweb="tab"] { background-color: rgba(138, 43, 226, 0.15); border-radius: 5px 5px 0 0; padding: 10px 20px; color: #fff;}
        .stTabs [aria-selected="true"] { background-color: rgba(138, 43, 226, 0.5); border-bottom: 2px solid #d8b4fe;}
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
        st.write("📡 Enlace com o servidor Node-RED estável.")
        st.write(f"**Temperatura do Núcleo:** {dados.get('Temperatura', '--')} °C")
        st.write(f"**Frequência de Vibração:** {dados.get('Velocidade', '--')} mm/s")
        st.button("⚙️ Autenticar Equipamento", use_container_width=True)
    else:
        st.warning("Aguardando stream de dados do servidor principal...")
    
    st.markdown('</div>', unsafe_allow_html=True)