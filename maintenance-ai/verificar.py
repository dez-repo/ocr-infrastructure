"""Verificacao independente dos numeros da documentacao (FORZY, Sprint 4).

Recalcula, a partir do que esta no repositorio, cada numero citado nas
entregas 2, 4, 5, 6 e 7 e compara com o valor documentado. Nada aqui usa
rede nem chave de API, e nada no repositorio e sobrescrito: o que precisa
ser regerado (base documental, indice) e gerado numa pasta temporaria e
comparado com a versao versionada.

Uso:
    python verificar.py              # tudo, menos a trilha de visao (~1 min)
    python verificar.py --visao      # inclui as metricas da leitura de placas
    python verificar.py --so dados modelos rag cenarios apis agente visao

Saida: tabela no terminal + verificacao/relatorio_verificacao.md e .json.
Codigo de saida 0 se tudo bate, 1 se algum numero diverge.
"""
import argparse
import contextlib
import hashlib
import importlib
import io
import json
import os
import platform
import re
import sys
import tempfile
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parent
RAG = RAIZ / "sprint4_rag"
VIS = RAIZ.parent / "ocr-processor" / "pesquisa"   # codigo da leitura de placas (Sprints 2-4)
SAIDA = RAIZ / "verificacao"
sys.path[:0] = [str(RAG), str(RAIZ)]

# --------------------------------------------------------------------------
# Valores documentados. Cada um aponta para a entrega onde aparece.
# --------------------------------------------------------------------------
ESPERADO = {
    "dados": {
        "sha256 leituras.csv (prefixo)": "88fa0d2674a5c563",
        "sha256 motores.csv (prefixo)": "b04e0524a9a4fb9e",
        "sha256 tipos_falha.csv (prefixo)": "97b2e72a0c628375",
        "leituras (linhas)": 30000,
        "motores": 20,
        "leituras por motor": 1500,
        "inicio da base": "2026-01-01 00:00:00",
        "fim da base": "2026-01-02 00:59:00",
        "Normal": 26291, "Desbalanceamento": 1205, "Superaquecimento": 1718, "Falha mecanica": 786,
        "sensor real (leituras)": 50,
    },
    "modelos": {
        "motores de teste": "[1, 2, 6, 9, 16, 18]",
        "leituras de teste": 9000,
        "features": 34,
        "classificador: acuracia": 0.967, "classificador: F1-macro": 0.852, "classificador: F1-weighted": 0.967,
        "classificador: F1 Desbalanceamento": 0.796, "classificador: F1 Superaquecimento": 0.818,
        "classificador: F1 Falha mecanica": 0.806,
        "detector: acuracia": 0.981, "detector: F1-macro": 0.954, "detector: F1-weighted": 0.981,
        "detector: ROC-AUC": 0.989, "detector: PR-AUC": 0.958,
        "detector: precisao Anomalia": 0.901, "detector: recall Anomalia": 0.936,
        "detector: erro nas 10 primeiras leituras de cada episodio": 0.189,
    },
    "rag": {
        "documentos regerados identicos ao versionado": "105/105",
        "documentos": 105, "manuais": 4, "procedimentos": 5, "normas": 1, "ordens de servico": 95,
        "trechos": 204, "dimensoes TF-IDF": 10630,
        "perguntas com resposta": 19, "hit@1": 0.842, "hit@3": 1.0, "MRR": 0.904,
        "negativas barradas": "1/2",
    },
    "cenarios": {
        "cenarios": 8,
        "contexto recalculado igual ao registrado": "8/8",
        "respostas versionadas iguais a cenarios.json": "8/8",
        "cenarios que citam [PROC-SEGURANCA] sem trecho no contexto": 4,
    },
    "apis": {
        "assistente GET /": "ok",
        "assistente POST /perguntar sem chave": 503,
        "assistente POST /contexto: fontes iguais as registradas no C1": True,
        "anomalias GET /": "ok",
        "anomalias POST /anomalia: score": 0.78,
        "anomalias POST /anomalia: severidade": "alto",
    },
    "agente": {
        "operacao normal: Normal": 0.826,
        "superaquecimento: Superaquecimento": 0.755,
        "ambigua: Superaquecimento": 0.492,
        "ambigua: Desbalanceamento": 0.303,
        "ambigua: nivel de risco": "incerto",
    },
    "visao": {
        "A acuracia de campo": 0.352, "B acuracia de campo": 0.748, "B4 acuracia de campo": 0.757,
        "C acuracia de campo": 0.957, "C3n acuracia de campo": 0.948, "C4 acuracia de campo": 0.810,
        "C4r acuracia de campo": 0.952, "R acuracia de campo": 0.852, "Rr acuracia de campo": 0.952,
        "B errados": 19, "B4 errados": 9, "C errados": 3, "C4 errados": 0, "R errados": 1,
        "R chamadas ao multimodal": 17,
    },
}

DOC = {"dados": "entrega 2", "modelos": "entrega 4", "rag": "entrega 5", "cenarios": "entrega 7",
       "apis": "entregas 6 e 7", "agente": "entrega 7", "visao": "entrega 1 / trilha de visao"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def silencioso(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


# --------------------------------------------------------------------------
def v_dados():
    import pandas as pd
    lei = pd.read_csv(RAIZ / "leituras.csv")
    mot = pd.read_csv(RAIZ / "motores.csv")
    cont = lei.falha.value_counts()
    nomes = {0: "Normal", 1: "Desbalanceamento", 2: "Superaquecimento", 3: "Falha mecanica"}
    out = {
        "sha256 leituras.csv (prefixo)": sha(RAIZ / "leituras.csv"),
        "sha256 motores.csv (prefixo)": sha(RAIZ / "motores.csv"),
        "sha256 tipos_falha.csv (prefixo)": sha(RAIZ / "tipos_falha.csv"),
        "leituras (linhas)": len(lei), "motores": len(mot),
        "leituras por motor": int(lei.groupby("motor_id").size().unique()[0]),
        "inicio da base": lei.timestamp.min(), "fim da base": lei.timestamp.max(),
        "sensor real (leituras)": len(pd.read_csv(RAIZ / "dados_sensor_real" / "amostra_sensor_real.csv")),
    }
    out.update({nomes[k]: int(v) for k, v in cont.items()})
    return out


def v_modelos():
    import numpy as np
    from sklearn.metrics import (accuracy_score, average_precision_score, f1_score,
                                 precision_score, recall_score, roc_auc_score)
    from dados_operacionais import _base, _cache
    df = _base()
    pf, pa = _cache["falhas"], _cache["anom"]
    te = df[df.motor_id.isin(pa["motores_teste"])]
    y = te.falha.values
    p = pf["modelo"].predict(te.reindex(columns=pf["feature_cols"], fill_value=0))
    s = pa["modelo"].predict_proba(te.reindex(columns=pa["feature_cols"], fill_value=0))[:, 1]
    yb, pb = (y > 0).astype(int), (s >= 0.5).astype(int)
    f1c = f1_score(y, p, average=None)
    # erro do detector nas 10 primeiras leituras de cada janela de falha, pelo
    # mesmo metodo do notebook 3 (secao 6): a janela recomeca a cada troca de
    # valor de `falha`, por motor
    t = te.assign(acertou=((y > 0).astype(int) == pb))
    pos = t.groupby("motor_id", group_keys=False).apply(
        lambda g: g.sort_values("timestamp").groupby((g.falha != g.falha.shift()).cumsum()).cumcount())
    t = t.assign(pos=pos)
    ini = t[(t.falha > 0) & (t.pos < 10)]
    erros, total = int((~ini.acertou).sum()), len(ini)
    r = lambda x: round(float(x), 3)  # noqa: E731
    return {
        "motores de teste": str(sorted(pa["motores_teste"])), "leituras de teste": len(te),
        "features": len(pf["feature_cols"]),
        "classificador: acuracia": r(accuracy_score(y, p)), "classificador: F1-macro": r(f1_score(y, p, average="macro")),
        "classificador: F1-weighted": r(f1_score(y, p, average="weighted")),
        "classificador: F1 Desbalanceamento": r(f1c[1]), "classificador: F1 Superaquecimento": r(f1c[2]),
        "classificador: F1 Falha mecanica": r(f1c[3]),
        "detector: acuracia": r(accuracy_score(yb, pb)), "detector: F1-macro": r(f1_score(yb, pb, average="macro")),
        "detector: F1-weighted": r(f1_score(yb, pb, average="weighted")),
        "detector: ROC-AUC": r(roc_auc_score(yb, s)), "detector: PR-AUC": r(average_precision_score(yb, s)),
        "detector: precisao Anomalia": r(precision_score(yb, pb)), "detector: recall Anomalia": r(recall_score(yb, pb)),
        "detector: erro nas 10 primeiras leituras de cada episodio": r(erros / total),
    }


def v_rag():
    import config
    tmp = Path(tempfile.mkdtemp(prefix="forzy_verif_"))
    original_docs, original_idx = config.DOCS, config.INDICE
    config.DOCS, config.INDICE = tmp / "documentacao", tmp / "indice" / "indice_tfidf.joblib"
    config.DOCS.mkdir(parents=True)
    try:
        for mod in ("gerar_documentacao", "indexar"):
            sys.modules.pop(mod, None)
        gd = importlib.import_module("gerar_documentacao")
        silencioso(gd.main)
        novos = sorted(config.DOCS.glob("*.md"))
        iguais = sum((original_docs / f.name).exists() and (original_docs / f.name).read_bytes() == f.read_bytes()
                     for f in novos)
        idx_mod = importlib.import_module("indexar")
        silencioso(idx_mod.main)
        import joblib
        idx = joblib.load(config.INDICE)
    finally:
        config.DOCS, config.INDICE = original_docs, original_idx
    tipos = [t["tipo"] for t in idx["trechos"]]
    por_doc = {}
    for t in idx["trechos"]:
        por_doc[t["doc_id"]] = t["tipo"]
    out = {"documentos regerados identicos ao versionado": f"{iguais}/{len(list(original_docs.glob('*.md')))}",
           "documentos": len(por_doc),
           "manuais": sum(v == "manual" for v in por_doc.values()),
           "procedimentos": sum(v == "procedimento" for v in por_doc.values()),
           "normas": sum(v == "norma" for v in por_doc.values()),
           "ordens de servico": sum(v == "ordem_servico" for v in por_doc.values()),
           "trechos": len(tipos), "dimensoes TF-IDF": int(idx["matriz"].shape[1])}
    # avaliacao da recuperacao com o indice VERSIONADO (o que o assistente usa)
    import avaliar_recuperacao as ar
    from recuperacao import buscar
    h1 = h3 = npos = neg_ok = nneg = 0
    rr = 0.0
    for q, m, ini, fim, esperado in ar.P:
        docs = [x["doc_id"] for x in buscar(q, motor_id=m, inicio=ini, fim=fim, k=3)]
        if esperado:
            npos += 1
            pos = next((i for i, d in enumerate(docs) if d in esperado), None)
            h1 += pos == 0
            h3 += pos is not None
            rr += 1 / (pos + 1) if pos is not None else 0
        else:
            nneg += 1
            neg_ok += not docs
    out.update({"perguntas com resposta": npos, "hit@1": round(h1 / npos, 3), "hit@3": round(h3 / npos, 3),
                "MRR": round(rr / npos, 3), "negativas barradas": f"{neg_ok}/{nneg}"})
    return out


def v_cenarios():
    from assistente import extrair_filtros, montar_contexto
    reg = json.loads((RAG / "resultados" / "cenarios.json").read_text(encoding="utf-8"))
    ctx_ok = resp_ok = fantasma = 0
    for c in reg:
        f = extrair_filtros(c["pergunta"])
        _, fontes, _ = montar_contexto(c["pergunta"], f)
        ctx_ok += fontes == c["fontes_no_contexto"]
        arq = RAG / "resultados" / "sessao" / f"{c['id']}.resposta.md"
        resp_ok += arq.exists() and arq.read_text(encoding="utf-8").strip() == (c["resposta"] or "").strip()
        citadas = set(re.findall(r"\[([A-Z][A-Za-z0-9#\-]+)\]", c["resposta"] or ""))
        fantasma += "PROC-SEGURANCA" in citadas and not any(x.startswith("PROC-SEGURANCA") for x in fontes)
    n = len(reg)
    return {"cenarios": n, "contexto recalculado igual ao registrado": f"{ctx_ok}/{n}",
            "respostas versionadas iguais a cenarios.json": f"{resp_ok}/{n}",
            "cenarios que citam [PROC-SEGURANCA] sem trecho no contexto": fantasma}


def v_apis():
    from fastapi.testclient import TestClient
    c1 = json.loads((RAG / "resultados" / "cenarios.json").read_text(encoding="utf-8"))[0]
    chave = os.environ.pop("ANTHROPIC_API_KEY", None)
    try:
        import api_assistente
        cli = TestClient(api_assistente.app)
        out = {"assistente GET /": cli.get("/").json()["status"],
               "assistente POST /perguntar sem chave": cli.post("/perguntar", json={"pergunta": "teste"}).status_code,
               "assistente POST /contexto: fontes iguais as registradas no C1":
                   cli.post("/contexto", json={"pergunta": c1["pergunta"]}).json()["fontes"] == c1["fontes_no_contexto"]}
    finally:
        if chave:
            os.environ["ANTHROPIC_API_KEY"] = chave
    pasta = RAIZ / "FORZY_Sprint3_codigo_fonte"
    sys.path.insert(0, str(pasta))
    sys.modules.pop("main", None)
    main = importlib.import_module("main")
    sys.path.remove(str(pasta))
    c2 = TestClient(main.app)
    r = c2.post("/anomalia", json={"rotacao_rpm": 1795, "vibracao_mm_s": 2.3, "temperatura_c": 97, "corrente_a": 18.5}).json()
    out.update({"anomalias GET /": c2.get("/").json()["status"],
                "anomalias POST /anomalia: score": round(r["score_anomalia"], 2),
                "anomalias POST /anomalia: severidade": r["nivel_severidade"]})
    return out


def v_agente():
    import ferramenta_diagnostico as fd
    fd.MODELO_PATH = str(RAIZ / "modelo_falhas.joblib")
    n = fd.prever_falha_motor(1805, 2.1, 71, 13.2)
    s = fd.prever_falha_motor(1795, 2.3, 97, 18.5)
    a = fd.prever_falha_motor(1720, 8.2, 92, 15.5)
    return {"operacao normal: Normal": round(n["probabilidades_por_classe"]["Normal"], 3),
            "superaquecimento: Superaquecimento": round(s["probabilidades_por_classe"]["Superaquecimento"], 3),
            "ambigua: Superaquecimento": round(a["probabilidades_por_classe"]["Superaquecimento"], 3),
            "ambigua: Desbalanceamento": round(a["probabilidades_por_classe"]["Desbalanceamento"], 3),
            "ambigua: nivel de risco": a["nivel_risco"]}


def v_visao():
    sys.path[:0] = [str(VIS / "sprint3"), str(VIS / "sprint4")]
    from avaliar import avaliar, normaliza, CAMPOS
    gab = json.loads((VIS / "sprint3" / "dataset" / "gabarito.json").read_text(encoding="utf-8"))
    out = {}
    for aid in ("A", "B", "B4", "C", "C3n", "C4", "C4r", "R", "Rr"):
        L = json.loads((VIS / "sprint4" / "resultados" / "teste" / f"leituras_{aid}.json").read_text(encoding="utf-8"))
        d = avaliar(gab, L, aid)
        out[f"{aid} acuracia de campo"] = round(d.campos_corretos.sum() / (len(gab) * len(CAMPOS)), 3)
        if aid in ("B", "B4", "C", "C4", "R"):
            out[f"{aid} errados"] = int(d.campos_errados.sum())
        if aid == "R":
            out["R chamadas ao multimodal"] = sum(v.get("rota") != "B4" for v in L.values())
    return out


def garantir_indice():
    """O indice TF-IDF e gerado (nao versionado): monta na primeira execucao."""
    import config
    if config.INDICE.exists():
        return
    sys.modules.pop("indexar", None)
    silencioso(importlib.import_module("indexar").main)


VERIF = {"dados": v_dados, "modelos": v_modelos, "rag": v_rag, "cenarios": v_cenarios,
         "apis": v_apis, "agente": v_agente, "visao": v_visao}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--visao", action="store_true", help="inclui a trilha de visao (leitura de placas)")
    ap.add_argument("--so", nargs="+", choices=list(VERIF), help="roda so estas secoes")
    a = ap.parse_args()
    secoes = a.so or [s for s in VERIF if s != "visao" or a.visao]
    linhas, falhas, t0 = [], 0, time.time()
    garantir_indice()
    print(f"FORZY - verificacao dos numeros da documentacao ({len(secoes)} secoes)\n")
    for sec in secoes:
        ti = time.time()
        try:
            obtido = VERIF[sec]()
            erro = None
        except Exception as e:  # uma secao quebrada nao impede as outras
            obtido, erro = {}, f"{type(e).__name__}: {e}"
        print(f"== {sec} ({DOC[sec]}) {time.time() - ti:.1f}s")
        if erro:
            print(f"   ERRO  {erro}")
            linhas.append((sec, "(secao)", "-", erro, False))
            falhas += 1
            continue
        for k, esp in ESPERADO[sec].items():
            obt = obtido.get(k, "(nao calculado)")
            ok = bool(obt == esp)
            falhas += not ok
            linhas.append((sec, k, esp, obt, ok))
            print(f"   {'OK ' if ok else 'DIF'}  {k:58s} esperado {str(esp):>14s} | obtido {obt}")
    n_ok = sum(l[4] for l in linhas)
    resumo = f"{n_ok}/{len(linhas)} verificacoes conferem" + ("" if not falhas else f", {falhas} divergem")
    print(f"\n{resumo} em {time.time() - t0:.0f}s")
    import sklearn
    amb = (f"Python {platform.python_version()} | scikit-learn {sklearn.__version__} | "
           f"{platform.system()} {platform.machine()} | {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC")
    SAIDA.mkdir(exist_ok=True)
    md = ["# Relatorio de verificacao dos numeros", "", f"Gerado por `python verificar.py` · {amb}", "",
          f"**{resumo}.**", "", "| Secao | Verificacao | Esperado | Obtido | Confere |", "|---|---|---|---|---|"]
    md += [f"| {s} | {k} | {e} | {o} | {'sim' if ok else '**NAO**'} |" for s, k, e, o, ok in linhas]
    (SAIDA / "relatorio_verificacao.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (SAIDA / "relatorio_verificacao.json").write_text(json.dumps(
        {"ambiente": amb, "resumo": resumo, "itens": [dict(zip(("secao", "verificacao", "esperado", "obtido", "confere"),
                                                              map(str, l[:4])), confere=bool(l[4])) for l in linhas]},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print("-> verificacao/relatorio_verificacao.md")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
