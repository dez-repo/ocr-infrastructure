# Pesquisa: leitura de placas (Sprints 2–4)

Este é o código das abordagens avaliadas no conjunto de teste de 30 imagens. O worker de produção ([`../app`](../app)) roda a B4 portada daqui.

| Pasta | Sprint | O que tem |
|---|---|---|
| `sprint2/` | 2 | `ocr_prototype.py`, o pipeline clássico que virou o `baseline` do worker. Também as placas de exemplo e a `tabela_ativos.csv` |
| `sprint3/` | 3 | Abordagens A (baseline), B (híbrido CV+OCR) e C (multimodal). Gerador do dataset, avaliação, `dataset/` com 30 imagens e gabarito, e as leituras salvas |
| `sprint4/` | 4 | B4 (híbrido refinado), C4 (prompt refinado), roteamento B4→C4, validação de domínio, gerador do conjunto de calibração e avaliação |

As leituras da abordagem C (multimodal) foram feitas em sessão e estão salvas em `*/resultados/leituras_*.json`. A avaliação usa esses arquivos, sem chamar o modelo de novo.

```bash
cd sprint4
python gerar_dev.py          # conjunto de calibração (60 placas, seed 2026)
python executar.py           # roda B4 no dev e no teste
python avaliar4.py           # métricas a partir de resultados/*/leituras_*.json
```

Os números são conferidos no CI por [`maintenance-ai/verificar.py`](../../maintenance-ai/verificar.py) `--visao`.
