"""Sprint 4 - Executa uma abordagem sobre um conjunto (teste ou dev).

Uso:
  python3 executar.py --conjunto teste A B B4
  python3 executar.py --conjunto dev   B B4 --inicio 0 --fim 20

O conjunto de teste e o da Sprint 3 (../sprint3/dataset), congelado e so
lido. O conjunto de desenvolvimento (dataset_dev/) e onde os ajustes da
Sprint 4 sao calibrados. Grava resultados/<conjunto>/leituras_<X>.json no
contrato 4.3 do ARCHITECTURE.md. --inicio/--fim permitem rodar em blocos e
acumular no mesmo arquivo.
"""
import argparse
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "..", "sprint3"))
sys.path.insert(0, BASE)

CONJUNTOS = {
    "teste": os.path.join(BASE, "..", "sprint3", "dataset"),
    "dev": os.path.join(BASE, "dataset_dev"),
}


def abordagens():
    from abordagens import ABORDAGENS as S3  # A e B, congeladas
    from abordagem_b4 import abordagem_b4
    return {**S3, "B4": abordagem_b4}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--conjunto", choices=CONJUNTOS, default="dev")
    ap.add_argument("--inicio", type=int, default=0)
    ap.add_argument("--fim", type=int, default=None)
    a = ap.parse_args()

    dir_img = os.path.join(CONJUNTOS[a.conjunto], "imagens")
    dir_res = os.path.join(BASE, "resultados", a.conjunto)
    os.makedirs(dir_res, exist_ok=True)
    imagens = sorted(os.listdir(dir_img))[a.inicio:a.fim]
    fns = abordagens()
    for aid in a.ids:
        destino = os.path.join(dir_res, f"leituras_{aid}.json")
        saida = {}
        if os.path.exists(destino) and (a.inicio or a.fim):
            with open(destino, encoding="utf-8") as f:
                saida = json.load(f)
        for nome in imagens:
            saida[nome] = fns[aid](os.path.join(dir_img, nome))
            print(f"[{aid}] {nome:36s} {saida[nome]['tempo_s']:5.2f}s "
                  f"{saida[nome]['campos']['codigo']}", flush=True)
        with open(destino, "w", encoding="utf-8") as f:
            json.dump(dict(sorted(saida.items())), f, ensure_ascii=False, indent=2)
        print(f"-> {os.path.relpath(destino, BASE)} ({len(saida)} imagens)")


if __name__ == "__main__":
    main()
