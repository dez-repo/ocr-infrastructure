"""
extensao_anomalia.py
=====================
Extensão da Sprint 3 para a tool de diagnóstico já usada pelo agente
conversacional (ferramenta_diagnostico.py / agente_conversacional.py,
Sprint 2).

Não modifica ferramenta_diagnostico.py — adiciona uma segunda tool,
avaliar_anomalia_motor, que roda em paralelo à prever_falha_motor já
existente. Isso permite que o agente responda tanto "qual falha catalogada
parece ser" (Sprint 2, modelo_falhas.joblib) quanto "o quão fora do padrão
normal está" (Sprint 3, modelo_anomalias.joblib), mesmo quando a primeira
está com baixa confiança.

Requer modelo_anomalias.joblib (gerado por 3-deteccao_anomalias.ipynb) no
mesmo diretório.

Observação de design (mesma limitação já documentada na Sprint 2 para
prever_falha_motor): como o modelo foi treinado com features de janela
móvel (histórico do motor) mas esta função recebe apenas uma leitura
pontual, ela é tratada como uma "janela de tamanho 1" (média = valor
atual, desvio = 0, delta = 0). Essa aproximação tende a ser menos precisa
que a versão com histórico real do motor.
"""

from __future__ import annotations

import joblib
import numpy as np
import pandas as pd

MODELO_PATH = "modelo_anomalias.joblib"
_pacote = None


def _carregar_pacote():
    global _pacote
    if _pacote is None:
        _pacote = joblib.load(MODELO_PATH)
    return _pacote


def avaliar_anomalia_motor(rotacao_rpm: float, vibracao_mm_s: float,
                            temperatura_c: float, corrente_a: float) -> dict:
    """Tool complementar à prever_falha_motor, registrável no LLM via
    function calling.

    Args:
        rotacao_rpm: rotação do motor em RPM.
        vibracao_mm_s: amplitude de vibração em mm/s.
        temperatura_c: temperatura da carcaça/rolamento em °C.
        corrente_a: corrente elétrica consumida em Ampères.

    Returns:
        dict com score_anomalia (0-1), nivel_severidade, sensores_mais_relevantes
        (z-score vs. operação normal) e leitura_recebida.
    """
    pacote = _carregar_pacote()
    modelo = pacote["modelo"]
    feature_cols = pacote["feature_cols"]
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
    score_anomalia = float(modelo.predict_proba(X)[0][1])

    if score_anomalia < 0.3:
        nivel_severidade = "baixo"
    elif score_anomalia < 0.6:
        nivel_severidade = "medio"
    elif score_anomalia < 0.85:
        nivel_severidade = "alto"
    else:
        nivel_severidade = "critico"

    zscores = {}
    for sensor, valor in leitura.items():
        media = stats["media"][sensor]
        std = stats["std"][sensor] or 1e-6
        zscores[sensor] = round((valor - media) / std, 2)
    sensores_relevantes = sorted(zscores, key=lambda s: -abs(zscores[s]))[:2]

    return {
        "score_anomalia": round(score_anomalia, 3),
        "nivel_severidade": nivel_severidade,
        "sensores_mais_relevantes": sensores_relevantes,
        "zscores": zscores,
        "leitura_recebida": leitura,
        "aviso": (
            "Leitura pontual tratada como janela de tamanho 1 (cold start) — "
            "menos precisa que uma avaliação com histórico real do motor."
        ),
    }


TOOL_SCHEMA = {
    "name": "avaliar_anomalia_motor",
    "description": (
        "Avalia o quanto uma leitura de motor industrial foge do "
        "comportamento normal, retornando um score de anomalia (0-1), "
        "um nível de severidade e os sensores que mais contribuíram para "
        "o desvio. Complementa prever_falha_motor: útil quando a confiança "
        "do classificador de falhas está baixa/dividida, ou quando o "
        "padrão pode não ser um dos tipos de falha já catalogados."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "rotacao_rpm": {"type": "number", "description": "Rotação do motor em RPM"},
            "vibracao_mm_s": {"type": "number", "description": "Vibração em mm/s"},
            "temperatura_c": {"type": "number", "description": "Temperatura em °C"},
            "corrente_a": {"type": "number", "description": "Corrente elétrica em Ampères"},
        },
        "required": ["rotacao_rpm", "vibracao_mm_s", "temperatura_c", "corrente_a"],
    },
}


if __name__ == "__main__":
    exemplos = [
        dict(rotacao_rpm=1805, vibracao_mm_s=2.1, temperatura_c=71, corrente_a=13.2),   # normal
        dict(rotacao_rpm=1650, vibracao_mm_s=8.5, temperatura_c=72, corrente_a=13.5),   # desbalanceamento
        dict(rotacao_rpm=1720, vibracao_mm_s=8.2, temperatura_c=92, corrente_a=15.5),   # ambíguo (mesmo exemplo da Sprint 2)
    ]
    for ex in exemplos:
        print(ex, "->", avaliar_anomalia_motor(**ex))
