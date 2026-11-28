"""Sprint 4 - reavalia os modelos das Sprints 2 e 3 nos motores de teste.

Confere se os artefatos .joblib entregues reproduzem as metricas dos
relatorios, com as features de janela calculadas por dados_operacionais.py
(mesma funcao da Sprint 2) e o split por motor gravado no proprio artefato.

Uso: python3 reavaliar_modelos.py  -> evidencias/reavaliacao_modelos.txt
"""
import warnings

from sklearn.metrics import (accuracy_score, average_precision_score, classification_report,
                             f1_score, roc_auc_score)

from config import RAG
from dados_operacionais import _base, _cache

warnings.filterwarnings("ignore")


def main():
    df = _base()
    pf, pa = _cache["falhas"], _cache["anom"]
    te = df[df.motor_id.isin(pa["motores_teste"])]
    y = te.falha.values
    p = pf["modelo"].predict(te.reindex(columns=pf["feature_cols"], fill_value=0))
    s = pa["modelo"].predict_proba(te.reindex(columns=pa["feature_cols"], fill_value=0))[:, 1]
    yb, pb = (y > 0).astype(int), (s >= 0.5).astype(int)
    out = [f"Motores de teste: {pa['motores_teste']} ({len(te)} leituras)", "",
           "== Sprint 2 - classificador de falhas (RF multiclasse)",
           f"acuracia {accuracy_score(y, p):.3f} | F1-macro {f1_score(y, p, average='macro'):.3f} | "
           f"F1-weighted {f1_score(y, p, average='weighted'):.3f}",
           classification_report(y, p, digits=3, target_names=["Normal", "Desbalanceamento", "Superaquecimento", "Falha mecanica"]),
           "== Sprint 3 - detector de anomalias (RF binario, limiar 0,5)",
           f"acuracia {accuracy_score(yb, pb):.3f} | F1-macro {f1_score(yb, pb, average='macro'):.3f} | "
           f"F1-weighted {f1_score(yb, pb, average='weighted'):.3f} | ROC-AUC {roc_auc_score(yb, s):.3f} | "
           f"PR-AUC {average_precision_score(yb, s):.3f}",
           classification_report(yb, pb, digits=3, target_names=["Normal", "Anomalia"])]
    texto = "\n".join(out)
    (RAG / "evidencias").mkdir(exist_ok=True)
    (RAG / "evidencias" / "reavaliacao_modelos.txt").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
