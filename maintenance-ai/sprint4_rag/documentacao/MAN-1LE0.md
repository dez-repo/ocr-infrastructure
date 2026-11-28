---
id: MAN-1LE0
titulo: Manual tecnico resumido - motor Siemens 1LE0
tipo: manual
ativos: 1,5,9,13,17
data: 2025-03-01
fonte: SIMULADO - gerado por sprint4_rag/gerar_documentacao.py (nao e documento real da Forzy nem do fabricante)
---
# Manual tecnico resumido - motor Siemens 1LE0

Aplica-se aos motores 1, 5, 9, 13, 17 da frota monitorada.

## Dados construtivos

Motor de inducao trifasico, 4 polos, 60 Hz, carcaca de ferro fundido, IP55, isolamento classe F (155 °C), elevacao B.
Potencias instaladas nesta frota: 7.5 kW, 11 kW, 18.5 kW, 22 kW.

## Limites operacionais de referencia (frota Forzy)

| Grandeza | Operacao normal | Alerta | Parada para inspecao |
|---|---|---|---|
| Temperatura de carcaca | 60 a 77 °C | acima de 85 °C | acima de 95 °C |
| Vibracao (RMS, mancal) | 1,4 a 4,0 mm/s | acima de 4,5 mm/s | acima de 7,1 mm/s |
| Corrente | 10 a 14,5 A | acima de 15 A por mais de 10 min | acima de 17 A |
| Rotacao | 1.700 a 1.850 rpm | abaixo de 1.680 rpm | abaixo de 1.600 rpm |

Os limites sao os mesmos para todos os motores da frota monitorada e foram definidos a partir da
operacao normal registrada (media mais tres desvios-padrao, arredondada).

## Lubrificacao

Graxa recomendada: Shell Gadus S2 V100 2. Intervalo de relubrificacao: 4000 horas de operacao,
ou antes se a temperatura do mancal subir mais de 10 °C acima da media do proprio motor. Nao misturar
graxas de bases diferentes. Excesso de graxa tambem aquece o mancal.

## Inspecao periodica

Mensal: limpeza da tampa defletora e das aletas, inspecao visual de fixacao da base, leitura de vibracao
nos pontos marcados. Trimestral: termografia da caixa de ligacao e dos mancais, conferencia do aperto
dos terminais. Anual: medicao de resistencia de isolamento (megometro) com o motor desenergizado e bloqueado.

## Particularidades do modelo

O rolamento do lado oposto ao acionamento (LOA) e o primeiro a aquecer quando a graxa degrada; temperatura de carcaca acima de 85 °C com corrente normal costuma indicar lubrificacao, nao sobrecarga.
