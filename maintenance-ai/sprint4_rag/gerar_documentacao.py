"""Sprint 4 (RAG) - gera a base documental SIMULADA usada pelo assistente.

O projeto nao recebeu manuais nem ordens de servico reais da Forzy. Para que
o RAG possa ser construido e testado de ponta a ponta, este script gera,
de forma deterministica (semente 2026), quatro familias de documento, todas
marcadas como SIMULADO no cabecalho:

  manual          um por modelo de motor da frota (1LE0, M3BP, EQP-Global, W22)
  procedimento    troubleshooting por tipo de falha + seguranca + anomalia
  norma           referencia interna de severidade de vibracao
  ordem_servico   historico de manutencao: uma OS corretiva por episodio de
                  falha registrado em leituras.csv + uma preventiva por motor

Os valores de referencia (limites de temperatura, vibracao e corrente) foram
escolhidos para serem coerentes com a operacao normal de motor.db (media e
desvio de stats_normais), nao copiados de manual de fabricante.

Uso: python3 gerar_documentacao.py   -> documentacao/*.md
"""
import random

import pandas as pd

from config import DOCS, LEITURAS_CSV, MOTORES_CSV

SEMENTE = 2026
CABECALHO = "fonte: SIMULADO - gerado por sprint4_rag/gerar_documentacao.py (nao e documento real da Forzy nem do fabricante)"

FALHA = {1: "Desbalanceamento", 2: "Superaquecimento", 3: "Falha mecanica"}

MODELOS = {
    "1LE0": dict(fab="Siemens", carcaca="ferro fundido, IP55", isol="classe F (155 °C), elevacao B",
                 graxa="Shell Gadus S2 V100 2", intervalo=4000,
                 nota="O rolamento do lado oposto ao acionamento (LOA) e o primeiro a aquecer quando a "
                      "graxa degrada; temperatura de carcaca acima de 85 °C com corrente normal costuma "
                      "indicar lubrificacao, nao sobrecarga."),
    "M3BP": dict(fab="ABB", carcaca="ferro fundido, IP55", isol="classe F (155 °C), elevacao B",
                 graxa="Mobil Polyrex EM", intervalo=5000,
                 nota="O M3BP tem ventilador externo de aletas largas; acumulo de po industrial na tampa "
                      "defletora reduz a troca termica e e causa frequente de superaquecimento nesta frota."),
    "EQP-Global": dict(fab="Toshiba", carcaca="ferro fundido, IP55", isol="classe F (155 °C), elevacao B",
                       graxa="Polyrex EM (ou equivalente de base poliureia)", intervalo=3500,
                       nota="A base do EQP-Global e mais sensivel a afrouxamento dos parafusos de fixacao; "
                            "vibracao alta com rotacao estavel deve levar primeiro a inspecao da base e do "
                            "alinhamento antes de suspeitar de rolamento."),
    "W22": dict(fab="WEG", carcaca="ferro fundido, IP55", isol="classe F (155 °C), elevacao B",
                graxa="Mobil Polyrex EM", intervalo=4500,
                nota="O W22 traz pontos de medicao de vibracao marcados na carcaca (horizontal, vertical "
                     "e axial nos dois mancais); use sempre os mesmos pontos para comparar leituras."),
}

LIMITES = """## Limites operacionais de referencia (frota Forzy)

| Grandeza | Operacao normal | Alerta | Parada para inspecao |
|---|---|---|---|
| Temperatura de carcaca | 60 a 77 °C | acima de 85 °C | acima de 95 °C |
| Vibracao (RMS, mancal) | 1,4 a 4,0 mm/s | acima de 4,5 mm/s | acima de 7,1 mm/s |
| Corrente | 10 a 14,5 A | acima de 15 A por mais de 10 min | acima de 17 A |
| Rotacao | 1.700 a 1.850 rpm | abaixo de 1.680 rpm | abaixo de 1.600 rpm |

Os limites sao os mesmos para todos os motores da frota monitorada e foram definidos a partir da
operacao normal registrada (media mais tres desvios-padrao, arredondada)."""


def frontmatter(**kv):
    linhas = ["---"] + [f"{k}: {v}" for k, v in kv.items()] + [CABECALHO, "---", ""]
    return "\n".join(linhas)


def manuais(motores):
    for mod, d in MODELOS.items():
        ids = motores[motores.modelo == mod].motor_id.tolist()
        pots = sorted(motores[motores.modelo == mod].potencia_kw.unique())
        txt = frontmatter(id=f"MAN-{mod}", titulo=f"Manual tecnico resumido - motor {d['fab']} {mod}",
                          tipo="manual", ativos=",".join(map(str, ids)), data="2025-03-01")
        txt += f"""# Manual tecnico resumido - motor {d['fab']} {mod}

Aplica-se aos motores {", ".join(map(str, ids))} da frota monitorada.

## Dados construtivos

Motor de inducao trifasico, 4 polos, 60 Hz, carcaca de {d['carcaca']}, isolamento {d['isol']}.
Potencias instaladas nesta frota: {", ".join(f"{p:g} kW" for p in pots)}.

{LIMITES}

## Lubrificacao

Graxa recomendada: {d['graxa']}. Intervalo de relubrificacao: {d['intervalo']} horas de operacao,
ou antes se a temperatura do mancal subir mais de 10 °C acima da media do proprio motor. Nao misturar
graxas de bases diferentes. Excesso de graxa tambem aquece o mancal.

## Inspecao periodica

Mensal: limpeza da tampa defletora e das aletas, inspecao visual de fixacao da base, leitura de vibracao
nos pontos marcados. Trimestral: termografia da caixa de ligacao e dos mancais, conferencia do aperto
dos terminais. Anual: medicao de resistencia de isolamento (megometro) com o motor desenergizado e bloqueado.

## Particularidades do modelo

{d['nota']}
"""
        yield f"MAN-{mod}", txt


PROCEDIMENTOS = {
    "PROC-SUPERAQ": ("Procedimento de troubleshooting - superaquecimento", """## Sintomas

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
pelo procedimento normal e acionar o eletricista responsavel. Nao rearmar a protecao repetidas vezes."""),
    "PROC-DESBAL": ("Procedimento de troubleshooting - desbalanceamento", """## Sintomas

Vibracao alta e dispersa com rotacao instavel; temperatura e corrente pouco alteradas.

## Verificacoes, em ordem

1. Comparar a vibracao nos tres eixos: predominancia radial na frequencia de rotacao (1x) sugere desbalanceamento.
2. Verificar acumulo de material no ventilador, no acoplamento ou na carga acionada.
3. Conferir fixacao da base e dos parafusos de pe (pe manco gera sintoma parecido).
4. Verificar alinhamento do acoplamento.
5. Se a vibracao passar de 7,1 mm/s, parar para inspecao; balanceamento de campo so com equipe de preditiva."""),
    "PROC-MECANICA": ("Procedimento de troubleshooting - falha mecanica", """## Sintomas

Queda de rotacao combinada com vibracao e corrente altas: o motor esta fazendo mais forca para girar.

## Verificacoes, em ordem

1. Verificar travamento ou aumento de atrito na carga acionada.
2. Ouvir os mancais (ruido metalico, estalos) e medir temperatura dos mancais.
3. Inspecionar acoplamento e eixo (folga, trinca, desgaste de elementos elasticos).
4. Se a rotacao cair abaixo de 1.600 rpm ou a corrente passar de 17 A, parar para inspecao.

## Quando escalar

Falha mecanica pode evoluir para travamento do rotor. Qualquer desmontagem exige bloqueio e etiquetagem
(PROC-SEGURANCA) e equipe de manutencao mecanica."""),
    "PROC-ANOMALIA": ("Procedimento para alerta de anomalia sem falha classificada", """## Quando usar

Quando o detector de anomalias (Sprint 3) indica score alto, mas o classificador de falhas nao aponta uma
classe com confianca (probabilidades divididas ou classe Normal).

## O que fazer

1. Confirmar com leitura nova ou com a media dos ultimos 30 minutos; leitura isolada pode ser ruido.
2. Olhar quais sensores tem maior desvio (z-score) e seguir o procedimento da falha mais parecida.
3. Registrar ordem de servico de inspecao, mesmo sem falha confirmada.
4. Anomalia persistente por mais de 1 hora sem causa encontrada deve ser levada ao engenheiro de confiabilidade."""),
    "PROC-SEGURANCA": ("Procedimento de seguranca para intervencao em motores", """## Regra geral

Nenhuma intervencao que exija abrir a caixa de ligacao, remover protecoes, tocar partes girantes ou
desacoplar o motor pode ser feita com o equipamento energizado ou em movimento.

## Bloqueio e etiquetagem

1. Desligar pelo comando local e confirmar parada total.
2. Abrir e bloquear o seccionador, com cadeado e etiqueta individuais (NR-10 e NR-12).
3. Testar ausencia de tensao com instrumento adequado.
4. Somente profissional habilitado e autorizado executa a intervencao.

## Medicoes com o motor ligado

Medicao de corrente com alicate amperimetro nos cabos de alimentacao, fora da caixa de ligacao, e
medicao de vibracao e temperatura externas sao permitidas para pessoal treinado. Abrir a caixa de
ligacao com o motor energizado nao e permitido."""),
}

NORMA = ("NORM-VIB", "Referencia interna de severidade de vibracao", """## Zonas de severidade (RMS, mancal)

| Zona | Faixa | Interpretacao |
|---|---|---|
| A | ate 2,3 mm/s | motor novo ou recem-reformado |
| B | 2,3 a 4,5 mm/s | aceitavel para operacao continua |
| C | 4,5 a 7,1 mm/s | operacao limitada; programar intervencao |
| D | acima de 7,1 mm/s | risco de dano; parar para inspecao |

Faixas inspiradas na ISO 10816-3 para maquinas de 15 a 300 kW em base rigida, simplificadas para a frota
Forzy. A media da frota em operacao normal fica em torno de 2,7 mm/s (zona B).""")

ACOES = {
    1: ["Limpeza do ventilador e da tampa defletora; vibracao voltou a zona B.",
        "Reaperto dos parafusos de pe e correcao de pe manco; balanceamento nao foi necessario.",
        "Realinhamento do acoplamento com relogio comparador."],
    2: ["Limpeza das aletas e da tampa defletora obstruidas por po; temperatura normalizou em 40 minutos.",
        "Relubrificacao do mancal LOA (graxa vencida).",
        "Correcao de desequilibrio de tensao na alimentacao (conexao frouxa no CCM)."],
    3: ["Substituicao do elemento elastico do acoplamento desgastado.",
        "Troca do rolamento do lado acoplado (ruido metalico e folga radial).",
        "Remocao de material travando a carga acionada; atrito normalizado."],
}


def ordens_servico(motores, leituras):
    rng = random.Random(SEMENTE)
    for m, g in leituras.groupby("motor_id"):
        g = g.reset_index(drop=True)
        mod = motores.set_index("motor_id").loc[m, "modelo"]
        fab = motores.set_index("motor_id").loc[m, "fabricante"]
        data_prev = f"2025-{rng.randint(6, 12):02d}-{rng.randint(1, 28):02d}"
        txt = frontmatter(id=f"OS-M{m:02d}-PREV", titulo=f"OS preventiva - motor {m}", tipo="ordem_servico",
                          ativos=str(m), data=data_prev)
        txt += (f"# OS preventiva - motor {m} ({fab} {mod})\n\n## Registro\n\nData: {data_prev}. Tipo: preventiva.\n"
                f"Servico: relubrificacao dos mancais, limpeza da ventilacao, termografia da caixa de ligacao.\n"
                f"Resultado: sem anomalias. Status: concluida.\n")
        yield f"OS-M{m:02d}-PREV", txt
        f = g[g.falha > 0]
        if f.empty:
            continue
        seg = (f.index.to_series().diff() != 1).cumsum()
        for n, (_, ep) in enumerate(f.groupby(seg), 1):
            tipo = int(ep.falha.iloc[0])
            ini, fim = ep.timestamp.iloc[0], ep.timestamp.iloc[-1]
            pico = ep[["temperatura_c", "vibracao_mm_s", "corrente_a"]].max()
            rmin = ep.rotacao_rpm.min()
            data = fim[:10]
            oid = f"OS-M{m:02d}-{n:02d}"
            txt = frontmatter(id=oid, titulo=f"OS corretiva {n} - motor {m} - {FALHA[tipo]}",
                              tipo="ordem_servico", ativos=str(m), data=data, inicio=ini, fim=fim)
            txt += (f"# OS corretiva {n} - motor {m} ({fab} {mod}) - {FALHA[tipo]}\n\n## Registro\n\n"
                    f"Evento entre {ini} e {fim} ({len(ep)} min). Sintoma registrado: {FALHA[tipo].lower()}. "
                    f"Picos no periodo: temperatura {pico.temperatura_c:.1f} °C, vibracao {pico.vibracao_mm_s:.2f} mm/s, "
                    f"corrente {pico.corrente_a:.2f} A; rotacao minima {rmin:.0f} rpm.\n\n"
                    f"## Acao executada\n\n{rng.choice(ACOES[tipo])}\n\n"
                    f"Executante: tecnico de manutencao do turno. Status: concluida.\n")
            yield oid, txt


def main():
    motores = pd.read_csv(MOTORES_CSV)
    leituras = pd.read_csv(LEITURAS_CSV)
    DOCS.mkdir(parents=True, exist_ok=True)
    n = 0
    for gerador in (manuais(motores), ordens_servico(motores, leituras)):
        for did, txt in gerador:
            (DOCS / f"{did}.md").write_text(txt, encoding="utf-8")
            n += 1
    for did, (tit, corpo) in list(PROCEDIMENTOS.items()) + [(NORMA[0], NORMA[1:])]:
        tipo = "norma" if did.startswith("NORM") else "procedimento"
        txt = frontmatter(id=did, titulo=tit, tipo=tipo, ativos="todos", data="2025-03-01")
        (DOCS / f"{did}.md").write_text(txt + f"# {tit}\n\n{corpo}\n", encoding="utf-8")
        n += 1
    print(f"{n} documentos em {DOCS.relative_to(DOCS.parent.parent)}")


if __name__ == "__main__":
    main()
