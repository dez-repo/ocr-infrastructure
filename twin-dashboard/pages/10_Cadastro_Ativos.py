import streamlit as st
import pandas as pd
import datetime # <--- Adicionamos o import aqui!

NOME_DA_PAGINA = "Cadastro de Ativos"

st.set_page_config(page_title=f"Forzy - {NOME_DA_PAGINA}", layout="wide") 

st.markdown(f"""
    <style>
        [data-testid="stAppViewContainer"] {{ background-color: #0e1117; color: #c9d1d9; }}
        [data-testid="stHeader"] {{ background: rgba(0,0,0,0); }}
        [data-testid="stSidebar"] {{ background-color: #161b22 !important; border-right: 1px solid #30363d; }}
        h2 {{ color: #ffffff !important; font-weight: 800; letter-spacing: 2px; text-transform: uppercase; text-shadow: 2px 4px 8px rgba(0,0,0,0.5); }}
        .glass-panel {{ background: #1c2128; border: 1px solid #30363d; border-radius: 10px; padding: 25px; margin-top: 20px; }}
    </style>
""", unsafe_allow_html=True)

st.markdown(f"## 📋 {NOME_DA_PAGINA}")

st.markdown("""
<div class="glass-panel" style="margin-bottom: 20px;">
    <h4 style="color: #58a6ff; margin-bottom: 10px;">Gestão de Frota e Maquinário</h4>
    <p>Adicione, edite ou remova os ativos monitorados pelo sistema Forzy Digital Twin. Os dados preenchidos aqui refletem nos relatórios operacionais.</p>
</div>
""", unsafe_allow_html=True)

# Trocando os textos "2026-10-15" pelo formato oficial datetime.date(Ano, Mês, Dia)
if 'banco_ativos' not in st.session_state:
    st.session_state['banco_ativos'] = pd.DataFrame([
        {"TAG": "MOT-001", "Equipamento": "Motor WEG W22 15kW", "Setor": "Usinagem", "Status": "Operacional", "Próx. Manutenção": datetime.date(2026, 10, 15)},
        {"TAG": "BMB-014", "Equipamento": "Bomba de Resfriamento", "Setor": "Caldeira", "Status": "Alerta Térmico", "Próx. Manutenção": datetime.date(2026, 9, 12)},
        {"TAG": "SNS-102", "Equipamento": "Sensor de Vibração", "Setor": "Eixo Principal", "Status": "Operacional", "Próx. Manutenção": datetime.date(2027, 1, 10)},
    ])
# Exibindo a tabela editável
st.session_state['banco_ativos'] = st.data_editor(
    st.session_state['banco_ativos'],
    num_rows="dynamic", # Permite adicionar e excluir linhas
    use_container_width=True, # Ocupa a largura toda da tela
    hide_index=True, # Esconde aquela numeração lateral 0, 1, 2...
    column_config={
        "Status": st.column_config.SelectboxColumn(
            "Status Operacional",
            help="Condição atual do ativo",
            options=["Operacional", "Alerta Térmico", "Falha Crítica", "Em Manutenção"],
            required=True
        ),
        "Próx. Manutenção": st.column_config.DateColumn(
            "Próx. Manutenção",
            format="YYYY-MM-DD"
        )
    }
)

st.success("Tabela sincronizada. Alterações são salvas automaticamente na interface.")