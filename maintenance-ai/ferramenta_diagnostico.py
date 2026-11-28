"""
ferramenta_diagnostico.py
=========================
Implementação da tool `prever_falha_motor`, usada pelo agente conversacional
(`agente_conversacional.py`) via function calling.

Carrega `modelo_falhas.joblib` e expõe uma função pura que recebe as quatro
leituras instantâneas de um motor e retorna classe prevista, probabilidades
e os sensores que mais contribuíram para o diagnóstico.

Observação de design: o modelo em `modelo_falhas.joblib` foi treinado com
features de janela móvel (médias/desvios/tendência ao longo do histórico do
motor — ver `treinamento.ipynb`), pois isso melhora a performance offline.
Como o agente recebe apenas uma leitura pontual (sem histórico), tratamos
essa leitura como uma "janela de tamanho 1": média_móvel = valor atual,
desvio_móvel = 0, delta = 0. Essa aproximação é necessária para o cenário de
chat em tempo real e é uma limitação conhecida, discutida no relatório
(a versão completa do pipeline, com histórico real do motor, tende a ser
mais precisa que a inferência "cold start" usada aqui).
"""

from __future__ import annotations

import joblib
import numpy as np
import pandas as pd

MODELO_PATH = "modelo_falhas.joblib"
_pacote = None


def _carregar_pacote():
    global _pacote
    if _pacote is None:
        _pacote = joblib.load(MODELO_PATH)
    return _pacote


def prever_falha_motor(rotacao_rpm: float, vibracao_mm_s: float,
                        temperatura_c: float, corrente_a: float) -> dict:
    """Tool registrada no LLM via function calling.

    Args:
        rotacao_rpm: rotação do motor em RPM.
        vibracao_mm_s: amplitude de vibração em mm/s.
        temperatura_c: temperatura da carcaça/rolamento em °C.
        corrente_a: corrente elétrica consumida em Ampères.

    Returns:
        dict com classe_prevista (código e nome), probabilidades por classe,
        nível de risco e sensores que mais contribuíram (z-score vs. operação
        normal).
    """
    pacote = _carregar_pacote()
    modelo = pacote["modelo"]
    feature_cols = pacote["feature_cols"]
    mapa_falha = pacote["mapa_falha"]
    stats = pacote["stats_normais"]

    leitura = {
        "rotacao_rpm": rotacao_rpm,
        "vibracao_mm_s": vibracao_mm_s,
        "temperatura_c": temperatura_c,
        "corrente_a": corrente_a,
    }

    linha = {}
    for sensor, valor in leitura.items():
        linha[sensor] = valor
        linha[f"{sensor}_media_10"] = valor
        linha[f"{sensor}_media_30"] = valor
        linha[f"{sensor}_std_10"] = 0.0
        linha[f"{sensor}_std_30"] = 0.0
        linha[f"{sensor}_delta"] = 0.0

    linha["potencia_kw"] = stats["potencia_kw_default"]
    linha["ano_instalacao"] = stats["ano_instalacao_default"]
    for col in feature_cols:
        if col.startswith("fab_") or col.startswith("mod_"):
            linha.setdefault(col, 0)

    X = pd.DataFrame([linha])[feature_cols]
    probas = modelo.predict_proba(X)[0]
    classes = modelo.classes_
    codigo_previsto = int(classes[np.argmax(probas)])
    prob_previsto = float(np.max(probas))

    # sensores mais relevantes: z-score em relação à operação normal
    zscores = {}
    for sensor, valor in leitura.items():
        media = stats["media"][sensor]
        std = stats["std"][sensor] or 1e-6
        zscores[sensor] = round((valor - media) / std, 2)
    sensores_relevantes = sorted(zscores, key=lambda s: -abs(zscores[s]))[:2]

    if codigo_previsto == 0:
        nivel_risco = "baixo"
    elif prob_previsto >= 0.75:
        nivel_risco = "alto"
    elif prob_previsto >= 0.5:
        nivel_risco = "médio"
    else:
        nivel_risco = "incerto"

    return {
        "classe_prevista_codigo": codigo_previsto,
        "classe_prevista_nome": mapa_falha[codigo_previsto],
        "probabilidade": round(prob_previsto, 3),
        "probabilidades_por_classe": {
            mapa_falha[int(c)]: round(float(p), 3) for c, p in zip(classes, probas)
        },
        "nivel_risco": nivel_risco,
        "sensores_mais_relevantes": sensores_relevantes,
        "zscores": zscores,
        "leitura_recebida": leitura,
    }


if __name__ == "__main__":
    exemplos = [
        dict(rotacao_rpm=1805, vibracao_mm_s=2.1, temperatura_c=71, corrente_a=13.2),
        dict(rotacao_rpm=1720, vibracao_mm_s=8.2, temperatura_c=92, corrente_a=15.5),
        dict(rotacao_rpm=1790, vibracao_mm_s=3.1, temperatura_c=80, corrente_a=14.5),
    ]
    for ex in exemplos:
        print(ex, "->", prever_falha_motor(**ex))
