"""Sprint 4 (RAG) - avaliacao da recuperacao.

21 perguntas escritas pela equipe sobre a base documental simulada: 19 com o
documento esperado (e o filtro de ativo/periodo que o assistente aplicaria)
e 2 sem resposta na base, para calibrar o corte de score. Metricas: acerto
no 1o trecho (hit@1), entre os 3 primeiros (hit@3), MRR e, nas negativas,
se o corte barrou tudo.

As perguntas foram escritas por quem escreveu os documentos: a avaliacao
mede se o indice e os filtros funcionam, nao a cobertura da base frente a
perguntas reais de campo.

Uso: python3 avaliar_recuperacao.py [--score-minimo 0.08]
"""
import argparse
import json

from config import RESULTADOS, SCORE_MINIMO
from recuperacao import buscar

P = [  # (pergunta, motor, inicio, fim, documentos aceitos)
    ("motor 1 superaquecendo, o que verificar?", 1, None, None, {"PROC-SUPERAQ"}),
    ("vibracao alta e rotacao instavel, qual o procedimento", None, None, None, {"PROC-DESBAL"}),
    ("queda de rotacao com corrente alta", None, None, None, {"PROC-MECANICA"}),
    ("qual graxa usar no motor 4", 4, None, None, {"MAN-W22"}),
    ("intervalo de relubrificacao do motor 3", 3, None, None, {"MAN-EQP-Global"}),
    ("limite de temperatura para parar o motor 5", 5, None, None, {"MAN-1LE0"}),
    ("em que zona de severidade fica uma vibracao de 5 mm/s", None, None, None, {"NORM-VIB"}),
    ("posso abrir a caixa de ligacao com o motor ligado", None, None, None, {"PROC-SEGURANCA"}),
    ("score de anomalia alto mas o classificador nao aponta falha", None, None, None, {"PROC-ANOMALIA"}),
    ("o que foi feito no motor 2 no superaquecimento da tarde", 2, "2026-01-01 15:00", "2026-01-01 17:00", {"OS-M02-03"}),
    ("ultima manutencao preventiva do motor 7", 7, None, None, {"OS-M07-PREV"}),
    ("falha mecanica no motor 14, o que foi trocado", 14, None, None, {"OS-M14-01"}),
    ("por que o motor 6 superaquece", 6, None, None, {"MAN-M3BP", "PROC-SUPERAQ"}),
    ("base afrouxada no motor 11", 11, None, None, {"MAN-EQP-Global"}),
    ("pontos de medicao de vibracao do motor 8", 8, None, None, {"MAN-W22"}),
    ("desequilibrio de tensao entre fases", None, None, None, {"PROC-SUPERAQ"}),
    ("bloqueio e etiquetagem NR-10", None, None, None, {"PROC-SEGURANCA"}),
    ("megometro resistencia de isolamento do motor 9", 9, None, None, {"MAN-1LE0"}),
    ("desbalanceamento no motor 12 entre 10h e 12h", 12, "2026-01-01 10:00", "2026-01-01 12:00", {"OS-M12-01"}),
    ("qual a pressao do oleo do compressor de ar", None, None, None, set()),
    ("qual o preco de um motor novo e o prazo de entrega do fornecedor", None, None, None, set()),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--score-minimo", type=float, default=SCORE_MINIMO)
    a = ap.parse_args()
    linhas, h1, h3, rr, npos, neg_ok, nneg = [], 0, 0, 0.0, 0, 0, 0
    for q, m, ini, fim, esperado in P:
        r = buscar(q, motor_id=m, inicio=ini, fim=fim, k=3, score_minimo=a.score_minimo)
        docs = [x["doc_id"] for x in r]
        if esperado:
            npos += 1
            pos = next((i for i, d in enumerate(docs) if d in esperado), None)
            h1 += pos == 0
            h3 += pos is not None
            rr += 1 / (pos + 1) if pos is not None else 0
            ok = pos is not None
        else:
            nneg += 1
            ok = not docs
            neg_ok += ok
        linhas.append({"pergunta": q, "motor": m, "periodo": [ini, fim], "esperado": sorted(esperado),
                       "recuperado": [(x["doc_id"], x["score"]) for x in r], "ok": ok})
        print(f"{'OK ' if ok else 'ERR'} {q[:60]:60s} -> {[(d, s) for d, s in linhas[-1]['recuperado']]}")
    res = {"score_minimo": a.score_minimo, "perguntas_com_resposta": npos,
           "hit@1": round(h1 / npos, 3), "hit@3": round(h3 / npos, 3), "mrr": round(rr / npos, 3),
           "negativas_barradas": f"{neg_ok}/{nneg}", "detalhe": linhas}
    print({k: v for k, v in res.items() if k != "detalhe"})
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "avaliacao_recuperacao.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
