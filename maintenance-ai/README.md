# maintenance-ai: modelos e assistente RAG

Código da trilha de IA sobre os dados de sensor dos motores, das Sprints 2 a 4. A estrutura de pastas é a do projeto original, porque os scripts usam caminhos relativos a esta pasta.

| Arquivo / pasta | Sprint | O que é |
|---|---|---|
| `analise_exploratoria.py`, `treinamento.py`, `gerar_banco.py` | 2 | EDA, treino do RandomForest de falhas (`modelo_falhas.joblib`) e geração do `motor.db` |
| `agente_conversacional.py`, `ferramenta_diagnostico.py` | 2 | Agente com a ferramenta `prever_falha_motor` |
| `1-…`, `2-…`, `3-deteccao_anomalias.ipynb`, `extensao_anomalia.py` | 3 | Detecção de anomalias (`modelo_anomalias.joblib`), com split por motor |
| `FORZY_Sprint3_codigo_fonte/` | 3 | API FastAPI `POST /anomalia` sobre o modelo de anomalias |
| `quantica/` | 1 e 3 | Notebook do Challenge Quant e a integração QML (API `/predict` + dashboard) |
| `sprint4_rag/` | 4 | Assistente RAG: base documental simulada, índice TF-IDF, recuperação filtrada por ativo e período, API FastAPI |
| `verificar.py` | 4 | Recalcula os 73 números da documentação final (dados, modelos, RAG, cenários, APIs, agente, visão) |

Os dados vêm de `leituras.csv`, `motores.csv` e `tipos_falha.csv`, que são simulados e são a fonte de verdade. A amostra do sensor real fica em `dados_sensor_real/`. Os dois `.joblib` ficam versionados porque a verificação confere as métricas desses modelos exatos.

```bash
pip install -r requirements.txt
python verificar.py --visao                    # 73/73 → verificacao/relatorio_verificacao.md
cd sprint4_rag && uvicorn api_assistente:app   # assistente (ANTHROPIC_API_KEY opcional, ver .env.example)
```
