---
id: PROC-SUPERAQ
titulo: Procedimento de troubleshooting - superaquecimento
tipo: procedimento
ativos: todos
data: 2025-03-01
fonte: SIMULADO - gerado por sprint4_rag/gerar_documentacao.py (nao e documento real da Forzy nem do fabricante)
---
# Procedimento de troubleshooting - superaquecimento

## Sintomas

Temperatura de carcaca e corrente elevadas ao mesmo tempo, com rotacao e vibracao praticamente normais.
E o padrao que o classificador da Sprint 2 chama de Superaquecimento.

## Verificacoes, em ordem

1. Conferir a carga acionada: corrente acima de 15 A por mais de 10 minutos indica sobrecarga mecanica do processo.
2. Inspecionar ventilacao: tampa defletora obstruida, aletas sujas, ventilador danificado.
3. Medir tensao e desequilibrio entre fases na alimentacao (desequilibrio acima de 2% aquece o enrolamento).
4. Verificar lubrificacao dos mancais (graxa vencida ou em excesso).
5. Se a temperatura passar de 95 °C, programar parada para inspecao.

## Quando escalar

Cheiro de isolamento queimado, temperatura acima de 105 °C ou disparo de protecao termica: parar o motor
pelo procedimento normal e acionar o eletricista responsavel. Nao rearmar a protecao repetidas vezes.
