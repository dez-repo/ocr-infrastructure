"""Sprint 4 - Abordagem R: roteamento por confianca B4 -> C4.

Proximo passo definido no relatorio da Sprint 3. A leitura classica (B4)
roda sempre, local e barata. O multimodal (C4) so e chamado quando a B4 nao
e confiavel o bastante para aquela placa:

  aceita a B4 sozinha se:  os 7 campos sairam preenchidos e validos,
                           a imagem nao foi diagnosticada como sem nitidez,
                           e todo campo tem suporte >= SUPORTE_ROTA na fusao;
  senao chama a C4 e decide campo a campo:
    - C4 leu sem duvida                      -> valor da C4
    - C4 leu mas declarou duvida             -> aceita so se a B4 leu o MESMO
                                                valor (dois leitores
                                                independentes concordam)
    - C4 nao leu                             -> campo vazio
  e o registro final passa de novo pela validacao de dominio.

SUPORTE_ROTA = 0,70 foi escolhido no conjunto dev (resultados/dev/
calibracao.md): reduz em ~43% as chamadas ao multimodal com 3 valores
errados em 420 campos, contra 1 erro chamando o multimodal sempre.

--duvidas revisar gera a saida Rr (definida depois da execucao no teste):
mesmo roteamento, mas o campo em que a C4 declarou duvida e a B4 diverge
fica com o valor da C4 marcado para revisao humana, em vez de vazio.

Uso: python3 roteamento.py --conjunto teste [--duvidas revisar]
     (le resultados/<conjunto>/leituras_B4.json e leituras_C4_raw.json)
"""
import argparse
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
sys.path.insert(0, BASE)
from abordagem_c import parse_resposta  # noqa: E402
from avaliar import normaliza  # noqa: E402
from validacao import validar, CAMPOS  # noqa: E402
from executar import CONJUNTOS  # noqa: E402

SUPORTE_ROTA = 0.70


def b4_basta(b4):
    c = b4["campos"]
    return (all(c[k] for k in CAMPOS)
            and not b4["diagnostico"]["sem_nitidez"]
            and min(b4["suporte"][k] for k in CAMPOS) >= SUPORTE_ROTA)


def combinar(b4, resposta_c4, duvidas_modo="anular"):
    """Decisao campo a campo quando a C4 foi chamada.

    duvidas_modo="revisar" (saida Rr, definida depois do teste): o campo em
    duvida em que a B4 diverge fica com o valor da C4 e vai para revisao
    humana, em vez de ficar vazio.
    """
    lido = parse_resposta(resposta_c4)
    try:
        duvidas = set(json.loads(resposta_c4).get("duvidas") or [])
    except (json.JSONDecodeError, AttributeError):
        duvidas = set()
    final, origem, revisar = {}, {}, []
    for c in CAMPOS:
        v = lido[c]
        candidatos_b4 = {normaliza(b4["campos"][c]), normaliza(b4["fusao_bruta"][c])} - {""}
        if v and c not in duvidas:
            final[c], origem[c] = v, "C4"
        elif v and normaliza(v) in candidatos_b4:
            final[c], origem[c] = v, "C4+B4 concordam"
        elif v and duvidas_modo == "revisar":
            final[c], origem[c] = v, "C4 em duvida, B4 diverge: revisar"
            revisar.append(c)
        else:
            final[c], origem[c] = "", ("C4 em duvida, B4 diverge" if v else "C4 nao leu")
    final, motivos = validar(final, b4.get("dica_tipo", ""))
    return final, origem, motivos, [c for c in revisar if final[c]]


def rotear(b4, resposta_c4=None, duvidas_modo="anular"):
    if b4_basta(b4):
        return {"campos": b4["campos"], "rota": "B4", "origem": {c: "B4" for c in CAMPOS},
                "rejeitados": b4.get("rejeitados", []), "revisar": [], "tempo_s": b4["tempo_s"]}
    if resposta_c4 is None:
        raise ValueError("B4 nao e suficiente e nao ha leitura da C4 para esta placa")
    campos, origem, motivos, revisar = combinar(b4, resposta_c4, duvidas_modo)
    return {"campos": campos, "rota": "B4->C4", "origem": origem,
            "rejeitados": motivos, "revisar": revisar, "tempo_s": b4["tempo_s"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conjunto", choices=CONJUNTOS, default="teste")
    ap.add_argument("--duvidas", choices=["anular", "revisar"], default="anular")
    a = ap.parse_args()
    aid = "Rr" if a.duvidas == "revisar" else "R"
    d = os.path.join(BASE, "resultados", a.conjunto)
    with open(os.path.join(d, "leituras_B4.json"), encoding="utf-8") as f:
        b4 = json.load(f)
    with open(os.path.join(d, "leituras_C4_raw.json"), encoding="utf-8") as f:
        c4 = json.load(f)
    saida = {n: rotear(b4[n], c4.get(n, {}).get("resposta"), a.duvidas) for n in sorted(b4)}
    n_c4 = sum(r["rota"] != "B4" for r in saida.values())
    with open(os.path.join(d, f"leituras_{aid}.json"), "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=2)
    print(f"-> resultados/{a.conjunto}/leituras_{aid}.json: {len(saida) - n_c4} placas so com B4, "
          f"{n_c4} escaladas para C4")


if __name__ == "__main__":
    main()
