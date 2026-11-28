"""Sprint 4 - Leitura de UMA placa, ponta a ponta (uso do prototipo).

    python3 ler_placa.py foto.png
    python3 ler_placa.py foto.png --duvidas anular   # modo conservador
    python3 ler_placa.py foto.png --sem-multimodal   # so a leitura local

Fluxo: B4 local -> se a B4 nao basta e houver ANTHROPIC_API_KEY, chama a C4
(foto original + visao realcada) -> roteamento campo a campo -> validacao.
Sem chave de API, devolve a leitura da B4 e marca "pendente_multimodal".

Saida (stdout, JSON):
  campos       os 7 campos do contrato 4.1 ("" = nao lido com seguranca)
  revisar      campos com valor que pede conferencia humana
  rota         "B4" ou "B4->C4"
  origem       de onde veio cada campo
  rejeitados   valores descartados e o motivo
  diagnostico  nitidez e saturacao medidas na foto
"""
import argparse
import base64
import json
import os
import sys
import tempfile

import cv2

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from abordagem_b4 import ler as ler_b4  # noqa: E402
from abordagem_c4 import PROMPT_S4, MODELO_API  # noqa: E402
from realce import realcar  # noqa: E402
from roteamento import rotear, b4_basta  # noqa: E402


def chamar_c4(caminho):
    import anthropic
    im, _ = realcar(caminho)
    with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
        cv2.imwrite(tmp.name, im)
        imagens = [open(caminho, "rb").read(), open(tmp.name, "rb").read()]
    conteudo = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                             "data": base64.standard_b64encode(b).decode()}}
                for b in imagens]
    conteudo.append({"type": "text", "text": PROMPT_S4})
    msg = anthropic.Anthropic().messages.create(
        model=MODELO_API, max_tokens=500, messages=[{"role": "user", "content": conteudo}])
    return msg.content[0].text


def main():
    ap = argparse.ArgumentParser(description="Le a placa de identificacao de um ativo.")
    ap.add_argument("imagem")
    ap.add_argument("--duvidas", choices=["revisar", "anular"], default="revisar")
    ap.add_argument("--sem-multimodal", action="store_true")
    a = ap.parse_args()

    b4 = ler_b4(a.imagem)
    saida = {"arquivo": os.path.basename(a.imagem), "diagnostico": b4["diagnostico"]}
    if b4_basta(b4):
        r = rotear(b4)
    elif a.sem_multimodal or not os.environ.get("ANTHROPIC_API_KEY"):
        r = {"campos": b4["campos"], "rota": "B4", "origem": {c: "B4" for c in b4["campos"]},
             "rejeitados": b4["rejeitados"], "pendente_multimodal": True,
             # a B4 sozinha nao passou no criterio de confianca: tudo vai p/ revisao
             "revisar": [c for c, v in b4["campos"].items() if v]}
    else:
        r = rotear(b4, chamar_c4(a.imagem), a.duvidas)
    saida.update({k: v for k, v in r.items() if k != "tempo_s"})
    print(json.dumps(saida, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
