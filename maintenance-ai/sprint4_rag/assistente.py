"""Sprint 4 (RAG) - assistente de manutencao com Geracao Aumentada por Recuperacao.

Fluxo de uma pergunta:

  1. extrair_filtros: identifica o ativo (motor 1 a 20), o periodo e, se o
     usuario informou, uma leitura pontual dos 4 sensores;
  2. dados operacionais: se ha ativo, resumo do periodo + saida dos modelos
     das Sprints 2 e 3 sobre esse historico (dados_operacionais.py); se ha
     leitura pontual, as duas tools do agente (classificacao + anomalia);
  3. recuperacao, em duas vias (recuperacao.py):
     - estruturada: ordens de servico do motor no periodo, por metadado;
     - por similaridade: trechos de manuais, procedimentos, normas e OS,
       filtrados por ativo e periodo e ranqueados por TF-IDF;
  4. geracao: o LLM recebe as INSTRUCOES abaixo + o contexto numerado por
     fonte + a pergunta, e responde citando as fontes entre colchetes.

Modos de geracao (mesmo prompt nos dois):
  --modo api     Claude via API da Anthropic (ANTHROPIC_API_KEY)
  --modo sessao  grava o prompt em resultados/sessao/<id>.prompt.md e le a
                 resposta de <id>.resposta.md, escrita por um leitor LLM que
                 recebeu so esse arquivo (como nas Sprints 3 e 4 de visao)

Uso:
  python3 assistente.py "O motor 2 teve anomalia entre 14h e 17h?"
  python3 assistente.py --modo sessao --id s1 "..."
"""
import argparse
import json
import re
import time

from config import MODELO_LLM, RESULTADOS
from dados_operacionais import diagnostico_leitura, periodo_disponivel, resumo_operacional
from recuperacao import buscar, historico_os

INSTRUCOES = """Voce e o assistente de manutencao da Forzy para a frota de 20 motores de inducao
monitorados (motores 1 a 20). Voce apoia tecnicos e engenheiros na investigacao e na resolucao de
problemas (troubleshooting); a decisao de intervir e sempre do profissional responsavel.

Regras:
1. Responda em portugues, de forma direta, comecando pela resposta a pergunta.
2. Use SOMENTE o CONTEXTO abaixo. Nao use conhecimento externo para numeros, limites, procedimentos
   ou historico. Se o contexto nao tiver a informacao pedida, diga claramente que ela nao esta
   disponivel na base e o que faltaria para responder; nao invente nem estime.
3. Cite a fonte de cada afirmacao entre colchetes com o id dela, por exemplo [DADOS-M02],
   [MODELO-ANOMALIAS-M02], [PROC-SUPERAQ#2]. Termine com uma linha "Fontes:" listando os ids usados.
4. Se a pergunta depende de um motor especifico e nenhum foi identificado (veja FILTROS), nao
   escolha um: peca o numero do motor (1 a 20) e, se for o caso, o periodo ou as leituras.
5. Resultado de modelo e indicio, nao certeza: informe a confianca/score e a observacao sobre o
   motor estar no conjunto de treino ou de teste do modelo, quando ela vier no contexto.
6. Seguranca: qualquer acao que envolva abrir a caixa de ligacao, remover protecoes, tocar partes
   girantes ou desacoplar o motor exige o motor desligado, bloqueado e etiquetado e um profissional
   habilitado [PROC-SEGURANCA]. Nunca autorize intervencao com o motor energizado. Em sinais de risco
   (temperatura acima de 95 °C, vibracao acima de 7,1 mm/s, cheiro de queimado), recomende acionar
   o responsavel.
7. Os dados e documentos desta base sao SIMULADOS; mencione isso se o usuario pedir um valor para
   uso real fora do prototipo.
8. Seja breve: no maximo cerca de 200 palavras, listas so quando houver passos."""

RE_MOTOR = re.compile(r"\bmotor(?:es)?\s*(?:n[º°o]?\.?\s*|numero\s*|#\s*)?(\d{1,3})\b", re.I)
RE_HORA = re.compile(r"\b(\d{1,2})\s*(?:h|:)\s*(\d{2})?\b", re.I)
RE_DATA = re.compile(r"\b(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?\b")
RE_LEIT = {
    "rotacao_rpm": re.compile(r"(\d+(?:[.,]\d+)?)\s*rpm", re.I),
    "vibracao_mm_s": re.compile(r"(\d+(?:[.,]\d+)?)\s*mm/s", re.I),
    "temperatura_c": re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:°\s*c|graus|ºc|c\b)", re.I),
    "corrente_a": re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:a\b|amp)", re.I),
}


def extrair_filtros(pergunta):
    f = {"motor_id": None, "inicio": None, "fim": None, "leitura": None, "notas": []}
    m = RE_MOTOR.search(pergunta)
    if m:
        f["motor_id"] = int(m.group(1))
    datas = RE_DATA.findall(pergunta)
    sem_datas = RE_DATA.sub(" ", pergunta)
    horas = [(int(h), int(mm or 0)) for h, mm in RE_HORA.findall(sem_datas) if int(h) < 24]
    if datas:
        f["inicio"] = f"{datas[0][0]} {datas[0][1] or '00:00'}"
        f["fim"] = f"{datas[-1][0]} {datas[-1][1] or '23:59'}" if len(datas) > 1 else f"{datas[0][0]} 23:59"
    elif horas:
        dia = periodo_disponivel()[0][:10]
        f["inicio"] = f"{dia} {horas[0][0]:02d}:{horas[0][1]:02d}"
        f["fim"] = f"{dia} {horas[-1][0]:02d}:{horas[-1][1]:02d}" if len(horas) > 1 else f"{dia} 23:59"
        f["notas"].append(f"horario sem data: assumido o dia {dia}, o dia coberto pela base")
    leit = {}
    for k, rx in RE_LEIT.items():
        mm = rx.search(pergunta)
        if mm:
            leit[k] = float(mm.group(1).replace(",", "."))
    if len(leit) == 4:
        f["leitura"] = leit
    elif leit:
        f["notas"].append(f"leitura incompleta ({', '.join(leit)}): o diagnostico pontual precisa dos 4 sensores")
    return f


def montar_contexto(pergunta, filtros):
    blocos, fontes, extras = [], [], []
    mid = filtros["motor_id"]
    if mid is not None:
        r = resumo_operacional(mid, filtros["inicio"], filtros["fim"])
        if "erro" in r:
            blocos.append(f"[DADOS-M{mid:02d}] {r['erro']}")
            fontes.append(f"DADOS-M{mid:02d}")
        else:
            extras += [e["tipo"] for e in r["falhas_registradas_no_historico"]]
            modelos = {k: r.pop(k) for k in ("deteccao_anomalias_sprint3", "classificador_falhas_sprint2")}
            blocos.append(f"[DADOS-M{mid:02d}] Resumo operacional do periodo:\n{json.dumps(r, ensure_ascii=False)}")
            blocos.append(f"[MODELO-ANOMALIAS-M{mid:02d}] {json.dumps(modelos['deteccao_anomalias_sprint3'], ensure_ascii=False)}")
            blocos.append(f"[MODELO-FALHAS-M{mid:02d}] {json.dumps(modelos['classificador_falhas_sprint2'], ensure_ascii=False)}")
            fontes += [f"DADOS-M{mid:02d}", f"MODELO-ANOMALIAS-M{mid:02d}", f"MODELO-FALHAS-M{mid:02d}"]
    if filtros["leitura"]:
        d = diagnostico_leitura(**filtros["leitura"])
        extras += [k for k, v in d["classificador_falhas_sprint2"]["probabilidades_por_classe"].items()
                   if v >= 0.2 and k != "Normal"]
        blocos.append(f"[DIAGNOSTICO-LEITURA] Leitura pontual informada pelo usuario, avaliada pelos modelos "
                      f"(janela de tamanho 1):\n{json.dumps(d, ensure_ascii=False)}")
        fontes.append("DIAGNOSTICO-LEITURA")
    valido = mid is not None and 1 <= mid <= 20
    hist = historico_os(mid, filtros["inicio"], filtros["fim"]) if valido else []
    docs = [t for t in buscar(pergunta, motor_id=mid if valido else None,
                              inicio=filtros["inicio"], fim=filtros["fim"], extras=sorted(set(extras)))
            if t["doc_id"] not in {h["doc_id"] for h in hist}]
    for t in hist:
        blocos.append(f"[{t['id']}] (historico de manutencao do motor, por ativo e periodo)\n{t['texto']}")
        fontes.append(t["id"])
    for t in docs:
        blocos.append(f"[{t['id']}] ({t['tipo']}, {t['titulo']} — {t['secao']}; similaridade {t['score']})\n{t['texto']}")
        fontes.append(t["id"])
    docs = hist + docs
    return blocos, fontes, docs


def montar_prompt(pergunta, filtros, blocos):
    resumo_f = {k: v for k, v in filtros.items() if k != "notas"}
    ativo = (f"motor {filtros['motor_id']}" if filtros["motor_id"] is not None
             else "NENHUM ativo identificado na pergunta")
    return (f"{INSTRUCOES}\n\n=== FILTROS ===\nativo: {ativo}\n{json.dumps(resumo_f, ensure_ascii=False)}\n"
            f"{'; '.join(filtros['notas'])}\n\n=== CONTEXTO ===\n" + ("\n\n".join(blocos) or "(vazio)") +
            f"\n\n=== PERGUNTA ===\n{pergunta}\n")


def gerar_api(prompt):
    import anthropic
    msg = anthropic.Anthropic().messages.create(model=MODELO_LLM, max_tokens=700,
                                                messages=[{"role": "user", "content": prompt}])
    return msg.content[0].text, {"tokens_entrada": msg.usage.input_tokens, "tokens_saida": msg.usage.output_tokens}


def perguntar(pergunta, modo="api", id_execucao=None):
    t0 = time.time()
    filtros = extrair_filtros(pergunta)
    blocos, fontes, docs = montar_contexto(pergunta, filtros)
    prompt = montar_prompt(pergunta, filtros, blocos)
    reg = {"id": id_execucao, "pergunta": pergunta, "filtros": filtros, "fontes_no_contexto": fontes,
           "trechos_recuperados": [(d["id"], d["score"]) for d in docs],
           "tempo_preparo_s": round(time.time() - t0, 2)}
    if modo == "api":
        resposta, uso = gerar_api(prompt)
        reg.update(resposta=resposta, uso=uso, modo="api", modelo=MODELO_LLM)
    else:
        pasta = RESULTADOS / "sessao"
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / f"{id_execucao}.prompt.md").write_text(prompt, encoding="utf-8")
        arq = pasta / f"{id_execucao}.resposta.md"
        reg.update(modo="sessao", prompt=str((pasta / f"{id_execucao}.prompt.md").name),
                   resposta=arq.read_text(encoding="utf-8").strip() if arq.exists() else None)
    reg["fontes_citadas"] = sorted(set(re.findall(r"\[([A-Z][A-Za-z0-9#\-]+)\]", reg["resposta"] or "")))
    return reg


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pergunta")
    ap.add_argument("--modo", choices=["api", "sessao"], default="api")
    ap.add_argument("--id", default="pergunta")
    a = ap.parse_args()
    r = perguntar(a.pergunta, a.modo, a.id)
    print(r["resposta"] or f"(modo sessao: prompt gravado em resultados/sessao/{a.id}.prompt.md)")
    print("\n--- fontes no contexto:", ", ".join(r["fontes_no_contexto"]))
