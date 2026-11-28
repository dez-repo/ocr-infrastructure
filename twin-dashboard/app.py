import os
import streamlit as st
import requests

st.set_page_config(page_title="Forzy Digital Twin", layout="wide", initial_sidebar_state="expanded")

# Fundo Corporativo Neutro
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

API_BASE_URL = os.getenv("API_BASE_URL", "http://api:3000/v1")
AUTH_USERNAME = os.getenv("AUTH_USERNAME", "")
AUTH_PASSWORD = os.getenv("AUTH_PASSWORD", "")
ASSET_CODE = os.getenv("ASSET_CODE", "M-01")

def get_token():
    token = st.session_state.get("api_token")
    if token:
        return token
    try:
        r = requests.post(
            f"{API_BASE_URL}/auth/login",
            json={"username": AUTH_USERNAME, "password": AUTH_PASSWORD},
            timeout=2,
        )
        if r.status_code == 200:
            token = r.json().get("token")
            st.session_state["api_token"] = token
            return token
    except Exception:
        pass
    return None

def get_telemetry():
    token = get_token()
    if not token:
        return None
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(f"{API_BASE_URL}/assets/{ASSET_CODE}/telemetry", headers=headers, timeout=2)
        if r.status_code == 401:
            # token expirado/rejeitado: descarta para forçar novo login na próxima leitura.
            st.session_state.pop("api_token", None)
            return None
        if r.status_code == 200:
            body = r.json()
            readings = body.get("readings", {})
            return {
                "dados1": {
                    "Temperatura": readings.get("temperature"),
                    "Velocidade": readings.get("velocity"),
                    "Aceleração": readings.get("acceleration"),
                },
                "status": body.get("status"),
                "alerts": body.get("alerts", []),
            }
    except Exception:
        pass
    return None

data = get_telemetry()
st.session_state['telemetria_global'] = data

with st.sidebar:
    st.markdown("### 🛠️ Diagnóstico da Telemetria")
    if data:
        st.success("Conexão Estabelecida!")
        st.markdown("Dados recebidos da API (coleção Motor_Forzy):")
        st.json(data)
    else:
        st.error("Sem resposta do servidor.")
        st.info(f"Verifique se a API está no ar em {API_BASE_URL} e se AUTH_USERNAME/AUTH_PASSWORD estão corretos.")

if data and 'dados1' in data:
    motor = data['dados1']
    temp, vib, rot = f"{motor.get('Temperatura', '--')} °C", f"{motor.get('Velocidade', '--')} mm/s", f"{motor.get('Aceleração', '--')} RPM"
elif data and 'Temperatura' in data:
    temp, vib, rot = f"{data.get('Temperatura', '--')} °C", f"{data.get('Velocidade', '--')} mm/s", f"{data.get('Aceleração', '--')} RPM"
else:
    temp, vib, rot = "SEM SINAL", "SEM SINAL", "SEM SINAL"

st.markdown('<div class="forzy-logo">FORZY <span class="logo-highlight">DIGITAL TWIN</span></div>', unsafe_allow_html=True)

col_3d, col_ai = st.columns([1.2, 1])

with col_3d:
    motor_html = f"""
    <style>
        body {{ margin: 0; padding: 0; background-color: transparent !important; font-family: 'Segoe UI', Tahoma, sans-serif; }}
        .container-3d {{ position: relative; width: 100%; height: 450px; display: flex; justify-content: center; align-items: center; overflow: hidden; }}
        .balao {{ position: absolute; background: #1c2128; border: 1px solid #58a6ff; border-radius: 12px; padding: 12px 18px; color: #ffffff; font-weight: bold; font-size: 18px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); z-index: 10; }}
        .balao-label {{ color: #8b949e; font-size: 11px; text-transform: uppercase; display: block; margin-bottom: 4px; }}
        .balao-temp {{ border-color: #ff7b72; color: #ff7b72; }}
        .balao-temp .balao-label {{ color: #ff7b72; }}
        .balao-rot {{ border-color: #3fb950; }}
        .balao-rot .balao-label {{ color: #3fb950; }}
        .pos-temp {{ top: 5%; left: 5%; animation: levitar1 4s ease-in-out infinite; }}
        .pos-vib {{ top: 40%; right: 5%; animation: levitar2 3s ease-in-out infinite; }}
        .pos-rot {{ bottom: 10%; left: 10%; animation: levitar1 5s ease-in-out infinite; }}
        @keyframes levitar1 {{ 0% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-10px); }} 100% {{ transform: translateY(0px); }} }}
        @keyframes levitar2 {{ 0% {{ transform: translateY(0px); }} 50% {{ transform: translateY(8px); }} 100% {{ transform: translateY(0px); }} }}
    </style>

    <script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.1.1/model-viewer.min.js"></script>
    <div class="container-3d">
        <div class="balao pos-temp balao-temp"><span class="balao-label">🔥 Temperatura</span>{temp}</div>
        <div class="balao pos-vib"><span class="balao-label">〰️ Vibração</span>{vib}</div>
        <div class="balao pos-rot balao-rot"><span class="balao-label">⚙️ Rotação</span>{rot}</div>
        <model-viewer src="https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Models/master/2.0/GearboxAssy/glTF-Binary/GearboxAssy.glb" alt="Motor/Engrenagem 3D" auto-rotate camera-controls camera-orbit="45deg 55deg 2.5m" field-of-view="30deg" style="width: 100%; height: 100%; outline: none; filter: drop-shadow(0px 20px 30px rgba(0,0,0,0.8)); z-index: 1;"></model-viewer>
    </div>
    """
    st.components.v1.html(motor_html, height=480)

with col_ai:
    st.markdown("""
    <div class="rca-container">
        <div class="rca-header">🔴 ASSISTENTE OPERACIONAL: ANÁLISE RCA</div>
        <div class="rca-node rca-main-node"><b>Anomalia:</b> Falha Crítica na Malha Térmica</div>
        <div class="rca-split">
            <div class="rca-node rca-cause">Causa A: Sobrecorrente<br><span style="color:#8b949e">(25%)</span></div>
            <div class="rca-node rca-cause rca-critical"><b>Causa B: Falha Mecânica</b><br><span style="color:#ff7b72">(72%)</span></div>
        </div>
        <div style="font-size: 0.9em; color: #8b949e; border-top: 1px solid #30363d; padding-top: 10px;">
            <b>AÇÃO (Confiança: 72%):</b> Agendar termografia e análise de óleo no Motor 03.
        </div>
    </div>
    """, unsafe_allow_html=True)

st.divider()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Temperatura", temp, "Crítico", delta_color="inverse")
c2.metric("Vibração", vib, "Anômalo", delta_color="inverse")
c3.metric("Rotação", rot)
c4.metric("Desempenho", "2/3 Operantes", "-1 Falha", delta_color="inverse")