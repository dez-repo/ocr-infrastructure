import time
import streamlit as st

# Configuração da Página
st.set_page_config(
    page_title="Painel de Alertas e Estados - Motor",
    page_icon="⚙️",
    layout="wide",
)

# --- ESTADO DA APLICAÇÃO (Simulação de integração e tempo real) ---
if "estado_sistema" not in st.session_state:
    st.session_state.estado_sistema = "Saudável"
if "historico_alertas" not in st.session_state:
    st.session_state.historico_alertas = [
        {
            "id": 1,
            "timestamp": "19:00:00",
            "nivel": "Normal",
            "msg": "Sistema operando dentro da baseline esperada.",
        }
    ]


# Função para simular a chegada de um novo alerta analítico (Machine Learning / NLP)
def atualizar_dados_operacionais():
    # Alterna o estado para simular a detecção de um anomalia pelo modelo
    if st.session_state.estado_sistema == "Saudável":
        st.session_state.estado_sistema = "Atenção"
        novo_alerta = {
            "id": len(st.session_state.historico_alertas) + 1,
            "timestamp": time.strftime("%H:%M:%S"),
            "nivel": "Atenção",
            "msg": (
                "Desvio térmico identificado no Mancal 2. "
                "Resumo NLP: A temperatura subiu 12% acima da média operacional "
                "nas últimas 2 horas, indicando possível atrito mecânico inicial."
            ),
        }
        st.session_state.historico_alertas.insert(0, novo_alerta)
    elif st.session_state.estado_sistema == "Atenção":
        st.session_state.estado_sistema = "Crítico"
        novo_alerta = {
            "id": len(st.session_state.historico_alertas) + 1,
            "timestamp": time.strftime("%H:%M:%S"),
            "nivel": "Crítico",
            "msg": (
                "Vibração severa detectada no Eixo Principal. "
                "Resumo NLP: Modelo preditivo aponta probabilidade de falha "
                "iminente em 48h. Recomenda-se parada programada para inspeção."
            ),
        }
        st.session_state.historico_alertas.insert(0, novo_alerta)
    else:
        st.session_state.estado_sistema = "Saudável"
        novo_alerta = {
            "id": len(st.session_state.historico_alertas) + 1,
            "timestamp": time.strftime("%H:%M:%S"),
            "nivel": "Normal",
            "msg": (
                "Ativo normalizado após intervenção ou resfriamento do sistema."
            ),
        }
        st.session_state.historico_alertas.insert(0, novo_alerta)


# --- CABEÇALHO E CONTROLES DO PAINEL ---
st.title("🛡️ Painel Global de Alertas e Estados Operacionais")
st.markdown(
    "Visão consolidada de inteligência operacional para apoio à decisão e monitoramento proativo de ativos."
)

col_ctrl1, col_ctrl2 = st.columns([3, 1])
with col_ctrl1:
    st.info(
        "💡 **Dica:** Utilize o botão ao lado para simular a chegada de novos dados analíticos processados via Machine Learning e NLP."
    )
with col_ctrl2:
    if st.button(
        "🔄 Atualizar / Simular Evento",
        use_container_width=True,
        type="primary",
    ):
        atualizar_dados_operacionais()
        st.rerun()

st.divider()

# --- COMPONENTIZAÇÃO DOS ESTADOS (Cores Semânticas & UX/UI) ---
estado_atual = st.session_state.estado_sistema

# Definindo cores e mensagens baseadas no estado
if estado_atual == "Saudável":
    cor_borda = "green"
    icone = "🟢"
    descricao_estado = "O ativo opera dentro dos parâmetros nominais (Baseline)."
    acao_recomendada = "Nenhuma ação necessária. Acompanhamento rotineiro."
elif estado_atual == "Atenção":
    cor_borda = "orange"
    icone = "🟡"
    descricao_estado = (
        "Desvio comportamental detectado pelos modelos analíticos."
    )
    acao_recomendada = (
        "Inspecionar logs de temperatura e programar checagem preventiva."
    )
else:
    cor_borda = "red"
    icone = "🔴"
    descricao_estado = (
        "Anomalia severa ou risco iminente de falha estrutural."
    )
    acao_recomendada = (
        "**Ação Crítica:** Paralisar o equipamento imediatamente para manutenção corretiva."
    )

# Layout Principal em Colunas (Cards de Resumo & Decisão)
col_card1, col_card2 = st.columns(2)

with col_card1:
    st.subheader(f"{icone} Estado Atual do Ativo")
    st.markdown(
        f"""
        > **Status:** `{estado_atual}`
        > 
        > **Diagnóstico:** {descricao_estado}
        """,
        unsafe_allow_html=True,
    )

with col_card2:
    st.subheader("⚡ Apoio Inicial à Decisão (Recomendação)")
    st.markdown(
        f"""
        > {acao_recomendada}
        """,
        unsafe_allow_html=True,
    )

st.divider()

# --- HISTÓRICO DE EVENTOS E RESUMOS INTELIGENTES (NLP) ---
st.subheader("📜 Histórico de Eventos & Resumos Inteligentes (NLP)")
st.markdown(
    "Registro cronológico dos alertas gerados automaticamente pelo sistema de IA."
)

# Exibindo o histórico em formato de cards limpos
for alerta in st.session_state.historico_alertas:
    nivel = alerta["nivel"]
    if nivel == "Normal":
        tag_color = "green"
    elif nivel == "Atenção":
        tag_color = "orange"
    else:
        tag_color = "red"

    with st.container():
        c1, c2 = st.columns([1, 5])
        with c1:
            st.markdown(f"**[{alerta['timestamp']}]**")
            st.markdown(f":{tag_color}[**{nivel}**]")
        with c2:
            st.write(alerta["msg"])
        st.markdown("---")