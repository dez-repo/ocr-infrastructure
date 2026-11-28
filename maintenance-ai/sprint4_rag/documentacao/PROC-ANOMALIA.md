---
id: PROC-ANOMALIA
titulo: Procedimento para alerta de anomalia sem falha classificada
tipo: procedimento
ativos: todos
data: 2025-03-01
fonte: SIMULADO - gerado por sprint4_rag/gerar_documentacao.py (nao e documento real da Forzy nem do fabricante)
---
# Procedimento para alerta de anomalia sem falha classificada

## Quando usar

Quando o detector de anomalias (Sprint 3) indica score alto, mas o classificador de falhas nao aponta uma
classe com confianca (probabilidades divididas ou classe Normal).

## O que fazer

1. Confirmar com leitura nova ou com a media dos ultimos 30 minutos; leitura isolada pode ser ruido.
2. Olhar quais sensores tem maior desvio (z-score) e seguir o procedimento da falha mais parecida.
3. Registrar ordem de servico de inspecao, mesmo sem falha confirmada.
4. Anomalia persistente por mais de 1 hora sem causa encontrada deve ser levada ao engenheiro de confiabilidade.
