"""Sprint 4 (RAG) - caminhos e parametros compartilhados.

Tudo e relativo a pasta do projeto (a pasta acima de sprint4_rag/), para o
codigo rodar igual no Mac, no Colab e no Docker.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent          # pasta do projeto (GenAI)
RAG = Path(__file__).resolve().parent                  # sprint4_rag/

LEITURAS_CSV = RAIZ / "leituras.csv"
MOTORES_CSV = RAIZ / "motores.csv"
TIPOS_FALHA_CSV = RAIZ / "tipos_falha.csv"
MODELO_FALHAS = RAIZ / "modelo_falhas.joblib"          # Sprint 2 (classificacao multiclasse)
MODELO_ANOMALIAS = RAIZ / "modelo_anomalias.joblib"    # Sprint 3 (deteccao de anomalia)

DOCS = RAG / "documentacao"                            # base documental (SIMULADA)
INDICE = RAG / "indice" / "indice_tfidf.joblib"
RESULTADOS = RAG / "resultados"

K_PADRAO = 4                 # trechos recuperados por pergunta (um por documento)
MAX_OS = 2                   # no maximo 2 ordens de servico entre eles
SCORE_MINIMO = 0.08          # abaixo disso o trecho nao entra no contexto (calibrado em avaliar_recuperacao.py)
MODELO_LLM = "claude-sonnet-4-5"
