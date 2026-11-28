"""Sprint 4 (RAG) - dados operacionais e resultados dos modelos para o assistente.

Duas funcoes, que o assistente chama antes de gerar a resposta:

resumo_operacional(motor_id, inicio, fim)
    Le o historico do motor em leituras.csv, calcula as features de janela
    movel sobre o historico INTEIRO do motor (mesma funcao da Sprint 2, para
    a janela ser real e nao "cold start"), roda o classificador de falhas
    (Sprint 2) e o detector de anomalias (Sprint 3) em cada leitura do
    periodo e resume: estatisticas por sensor contra a linha de base,
    leituras acima dos limites de alerta, score de anomalia, classes
    previstas e os episodios de falha registrados no historico.

diagnostico_leitura(rotacao, vibracao, temperatura, corrente)
    Leitura pontual informada pelo usuario: chama as duas tools que o agente
    ja tinha (prever_falha_motor e avaliar_anomalia_motor), sem alteracao.
"""
import sys

import joblib
import pandas as pd

from config import LEITURAS_CSV, MODELO_ANOMALIAS, MODELO_FALHAS, MOTORES_CSV, RAIZ

sys.path.insert(0, str(RAIZ))
import extensao_anomalia  # noqa: E402  (Sprint 3, tool do agente)
import ferramenta_diagnostico  # noqa: E402  (Sprint 2, tool do agente)

ferramenta_diagnostico.MODELO_PATH = str(MODELO_FALHAS)
extensao_anomalia.MODELO_PATH = str(MODELO_ANOMALIAS)

SENSORES = ["rotacao_rpm", "vibracao_mm_s", "temperatura_c", "corrente_a"]
UNIDADE = {"rotacao_rpm": "rpm", "vibracao_mm_s": "mm/s", "temperatura_c": "°C", "corrente_a": "A"}
# limites de alerta dos manuais (documentacao/MAN-*.md, secao Limites operacionais)
ALERTA = {"temperatura_c": (">", 85), "vibracao_mm_s": (">", 4.5), "corrente_a": (">", 15), "rotacao_rpm": ("<", 1680)}
NOMES_FALHA = {0: "Normal", 1: "Desbalanceamento", 2: "Superaquecimento", 3: "Falha mecanica"}

_cache = {}


def _base():
    if "df" not in _cache:
        lei = pd.read_csv(LEITURAS_CSV)
        mot = pd.read_csv(MOTORES_CSV)
        df = lei.merge(mot, on="motor_id").sort_values(["motor_id", "timestamp"])
        for col in SENSORES:  # mesma engenharia de features da Sprint 2 (adicionar_features_janela)
            g = df.groupby("motor_id")[col]
            for w in (10, 30):
                df[f"{col}_media_{w}"] = g.transform(lambda s: s.rolling(w, min_periods=1).mean())
                df[f"{col}_std_{w}"] = g.transform(lambda s: s.rolling(w, min_periods=1).std().fillna(0))
            df[f"{col}_delta"] = g.diff().fillna(0)
        df = pd.get_dummies(df, columns=["fabricante", "modelo"], prefix=["fab", "mod"])
        df["fabricante"] = lei.merge(mot, on="motor_id").sort_values(["motor_id", "timestamp"])["fabricante"].values
        _cache["df"] = df
        _cache["falhas"] = joblib.load(MODELO_FALHAS)
        _cache["anom"] = joblib.load(MODELO_ANOMALIAS)
        _cache["motores"] = mot.set_index("motor_id")
    return _cache["df"]


def periodo_disponivel():
    df = _base()
    return df.timestamp.min(), df.timestamp.max()


def resumo_operacional(motor_id, inicio=None, fim=None):
    df = _base()
    if motor_id not in _cache["motores"].index:
        return {"erro": f"motor {motor_id} nao existe na base (motores 1 a {int(_cache['motores'].index.max())})"}
    d = df[df.motor_id == motor_id]
    if inicio:
        d = d[d.timestamp >= inicio]
    if fim:
        d = d[d.timestamp <= fim]
    if d.empty:
        ini, fim_ = periodo_disponivel()
        return {"erro": f"sem leituras do motor {motor_id} nesse periodo (base cobre {ini} a {fim_})"}
    pf, pa = _cache["falhas"], _cache["anom"]
    X = d.reindex(columns=pf["feature_cols"], fill_value=0)
    classe = pf["modelo"].predict(X)
    score = pa["modelo"].predict_proba(d.reindex(columns=pa["feature_cols"], fill_value=0))[:, 1]
    stats = pf["stats_normais"]
    m = _cache["motores"].loc[motor_id]
    sensores = {}
    for s in SENSORES:
        op, lim = ALERTA[s]
        acima = int((d[s] > lim).sum() if op == ">" else (d[s] < lim).sum())
        sensores[s] = {"media": round(d[s].mean(), 2), "min": round(d[s].min(), 2), "max": round(d[s].max(), 2),
                       "ultimo": round(d[s].iloc[-1], 2), "unidade": UNIDADE[s],
                       "z_media_vs_normal": round((d[s].mean() - stats["media"][s]) / stats["std"][s], 2),
                       f"leituras_alem_do_alerta ({op}{lim})": acima}
    f = d[d.falha > 0].reset_index(drop=True)
    episodios = []
    if not f.empty:
        idx_global = d.index[d.falha > 0]
        seg = (pd.Series(idx_global).diff() != 1).cumsum().values
        for _, ep in f.groupby(seg):
            episodios.append({"tipo": NOMES_FALHA[int(ep.falha.iloc[0])], "inicio": ep.timestamp.iloc[0],
                              "fim": ep.timestamp.iloc[-1], "leituras": len(ep)})
    pico = int(score.argmax())
    contagem = pd.Series(classe).map(NOMES_FALHA).value_counts().to_dict()
    return {
        "motor_id": motor_id, "fabricante": m.fabricante, "modelo": m.modelo,
        "potencia_kw": float(m.potencia_kw), "ano_instalacao": int(m.ano_instalacao),
        "periodo": {"inicio": d.timestamp.iloc[0], "fim": d.timestamp.iloc[-1], "leituras": len(d)},
        "sensores": sensores,
        "deteccao_anomalias_sprint3": {
            "score_medio": round(float(score.mean()), 3), "score_maximo": round(float(score.max()), 3),
            "momento_do_maximo": d.timestamp.iloc[pico],
            "leituras_com_score_>=_0.5": int((score >= 0.5).sum())},
        "classificador_falhas_sprint2": {"leituras_por_classe_prevista": {k: int(v) for k, v in contagem.items()}},
        "falhas_registradas_no_historico": episodios,
        "observacao_modelo": ("motor do conjunto de TESTE dos modelos (nunca visto no treino)"
                              if motor_id in pa["motores_teste"] else
                              "motor do conjunto de TREINO dos modelos: o desempenho aqui e otimista, "
                              "o modelo ja viu este historico"),
        "dados": "SIMULADOS (motor.db / leituras.csv, gerar_banco.py)",
    }


def diagnostico_leitura(rotacao_rpm, vibracao_mm_s, temperatura_c, corrente_a):
    args = dict(rotacao_rpm=rotacao_rpm, vibracao_mm_s=vibracao_mm_s,
                temperatura_c=temperatura_c, corrente_a=corrente_a)
    return {"classificador_falhas_sprint2": ferramenta_diagnostico.prever_falha_motor(**args),
            "deteccao_anomalias_sprint3": extensao_anomalia.avaliar_anomalia_motor(**args)}


if __name__ == "__main__":
    import json
    print(json.dumps(resumo_operacional(2, "2026-01-01 14:00", "2026-01-01 17:00"), ensure_ascii=False, indent=1))
