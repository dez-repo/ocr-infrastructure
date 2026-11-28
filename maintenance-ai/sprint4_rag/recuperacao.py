"""Sprint 4 (RAG) - recuperacao de contexto com filtro por ativo e periodo.

buscar(pergunta, motor_id=None, inicio=None, fim=None, k=4)
  1. filtro por ativo: fica o trecho cujo documento vale para o motor pedido
     (lista de ativos do cabecalho) ou para toda a frota ("todos");
  2. filtro por periodo: so se aplica a ordens de servico. Uma OS corretiva
     entra se o evento dela cruza o periodo pedido; uma OS sem horario entra
     se a data dela cai dentro do periodo. Manuais, procedimentos e normas
     nao tem periodo e sempre passam;
  3. ranking por similaridade de cosseno no espaco TF-IDF;
  4. corte: trechos com similaridade abaixo de SCORE_MINIMO nao entram;
  0. expansao da consulta: termos do dominio a partir de palavras do usuario
     (EXPANSAO) e, quando o assistente passa, os nomes das falhas que os
     modelos ou o historico apontaram (extras);
  5. diversidade: um trecho por documento (o melhor) e no maximo MAX_OS
     ordens de servico, para o historico de um motor com muitos eventos
     parecidos nao tomar o lugar do manual e do procedimento. Sem ativo
     identificado nenhuma OS entra: o historico de outro motor so confunde.
Devolve a lista de trechos com id, titulo, tipo, score e texto.
"""
import joblib
import numpy as np
from sklearn.preprocessing import normalize

from config import INDICE, K_PADRAO, SCORE_MINIMO, MAX_OS

_idx = None

# expansao de consulta pelo vocabulario do dominio: o tecnico escreve
# "vibrando", "esquentou", "travando"; os documentos dizem "vibracao",
# "superaquecimento", "falha mecanica". Gatilho (sem acento, caixa baixa) -> termos.
EXPANSAO = {
    "vibrand": "vibracao desbalanceamento severidade", "tremend": "vibracao desbalanceamento",
    "esquent": "temperatura superaquecimento", "quente": "temperatura superaquecimento",
    "aquecend": "temperatura superaquecimento", "superaquec": "superaquecimento temperatura",
    "travand": "falha mecanica rotacao", "travou": "falha mecanica rotacao", "barulh": "ruido rolamento falha mecanica",
    "corrente alta": "corrente sobrecarga", "desligar": "seguranca bloqueio",
    "manutenc": "ordem servico preventiva corretiva",
}


def expandir(pergunta, extras=()):
    import unicodedata
    p = unicodedata.normalize("NFKD", pergunta.lower()).encode("ascii", "ignore").decode()
    termos = [v for k, v in EXPANSAO.items() if k in p] + list(extras)
    return pergunta + (" " + " ".join(termos) if termos else "")


def _indice():
    global _idx
    if _idx is None:
        _idx = joblib.load(INDICE)
    return _idx


def _passa_filtro(t, motor_id, inicio, fim):
    if motor_id is not None and t["ativos"] != "todos" and motor_id not in t["ativos"]:
        return False
    if t["tipo"] == "ordem_servico" and (inicio or fim):
        lo, hi = inicio or "0000", fim or "9999"
        if t.get("inicio"):
            return t["inicio"] <= hi and t["fim"] >= lo
        return lo[:10] <= (t.get("data") or "") <= hi[:10]
    return True


def buscar(pergunta, motor_id=None, inicio=None, fim=None, k=K_PADRAO, score_minimo=SCORE_MINIMO,
           max_os=MAX_OS, extras=()):
    idx = _indice()
    q = normalize(idx["vetorizador"].transform([expandir(pergunta, extras)]))
    if motor_id is None:
        max_os = 0  # sem ativo identificado, OS de outro motor so confunde
    sims = (idx["matriz"] @ q.T).toarray().ravel()
    ordem = np.argsort(-sims)
    saida, vistos, n_os = [], set(), 0
    for i in ordem:
        t = idx["trechos"][i]
        if sims[i] < score_minimo:
            break
        if t["doc_id"] in vistos or (t["tipo"] == "ordem_servico" and n_os >= max_os):
            continue
        if _passa_filtro(t, motor_id, inicio, fim):
            vistos.add(t["doc_id"])
            n_os += t["tipo"] == "ordem_servico"
            saida.append({**{c: t[c] for c in ("id", "doc_id", "titulo", "secao", "tipo", "data")},
                          "score": round(float(sims[i]), 3), "texto": t["texto"]})
        if len(saida) == k:
            break
    return saida


def historico_os(motor_id, inicio=None, fim=None, limite=4):
    """Recuperacao ESTRUTURADA do historico de manutencao: as ordens de servico
    do motor que cruzam o periodo (sem periodo: as mais recentes), por
    metadado e nao por similaridade. Uma pergunta como "o motor 2 teve
    anomalia a tarde?" nao tem palavras em comum com a OS do evento, mas a OS
    e exatamente o historico que o tecnico precisa ver ao lado dos dados."""
    idx = _indice()
    docs = {}
    for t in idx["trechos"]:
        if t["tipo"] != "ordem_servico" or t["ativos"] == "todos" or motor_id not in t["ativos"]:
            continue
        if not _passa_filtro(t, motor_id, inicio, fim):
            continue
        docs.setdefault(t["doc_id"], []).append(t)
    ordem = sorted(docs, key=lambda d: (docs[d][0].get("inicio") or docs[d][0].get("data") or ""), reverse=True)
    saida = []
    for d in ordem[:limite]:
        partes = docs[d]
        saida.append({"id": d, "doc_id": d, "titulo": partes[0]["titulo"], "secao": "registro completo",
                      "tipo": "ordem_servico", "data": partes[0].get("data"), "score": None,
                      "texto": "\n".join(p["texto"] for p in partes)})
    return saida


if __name__ == "__main__":
    import sys
    for r in buscar(" ".join(sys.argv[1:]) or "motor superaquecendo o que verificar", motor_id=2):
        print(r["score"], r["id"], r["titulo"], "|", r["secao"])
