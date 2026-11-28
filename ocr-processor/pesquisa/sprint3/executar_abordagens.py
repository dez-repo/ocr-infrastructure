"""Sprint 3 - Executa uma abordagem sobre o conjunto de teste.

Uso: python3 executar_abordagens.py A B
Grava resultados/leituras_<X>.json conforme o contrato 4.3 do ARCHITECTURE.md.
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DIR_IMG = os.path.join(BASE, "dataset", "imagens")
DIR_RES = os.path.join(BASE, "resultados")
os.makedirs(DIR_RES, exist_ok=True)

from abordagens import ABORDAGENS  # noqa: E402


def main(ids):
    imagens = sorted(os.listdir(DIR_IMG))
    for aid in ids:
        fn = ABORDAGENS[aid]
        saida = {}
        for i, nome in enumerate(imagens, 1):
            saida[nome] = fn(os.path.join(DIR_IMG, nome))
            print(f"[{aid}] {i:2d}/{len(imagens)} {nome:34s} "
                  f"{saida[nome]['tempo_s']:5.2f}s  {saida[nome]['campos']['codigo']}",
                  flush=True)
        with open(os.path.join(DIR_RES, f"leituras_{aid}.json"), "w", encoding="utf-8") as f:
            json.dump(saida, f, ensure_ascii=False, indent=2)
        print(f"-> resultados/leituras_{aid}.json")


if __name__ == "__main__":
    main(sys.argv[1:] or ["A", "B"])
