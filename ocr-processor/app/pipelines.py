"""Pipelines de leitura disponíveis no worker, escolhidos por OCR_PIPELINE.

- `b4` (padrão): pipeline híbrido refinado na Sprint 4 (app/plate).
- `baseline`: pipeline da Sprint 2 (preprocess + extraction), mantido para
  comparação e como saída de emergência.

Cada pipeline recebe os bytes da imagem e a rotação e devolve
`{text, fields, image, review}`.
"""
import os

from .extraction import extract
from .plate import b4
from .plate.contract import para_contrato
from .preprocess import preprocess, to_gray

DEFAULT_PIPELINE = "b4"


def run_baseline(image_bytes: bytes, rotation: float) -> dict:
    binarized = preprocess(image_bytes, rotation=rotation)
    result = extract(binarized)
    return {**result, "image": binarized, "review": []}


def run_b4(image_bytes: bytes, rotation: float, read=b4.ler) -> dict:
    gray = to_gray(image_bytes, rotation)
    result = read(gray)
    return {
        "text": result["texto"],
        "fields": para_contrato(result["campos"], result["dica_tipo"]),
        "image": result["imagem"],
        "review": result["rejeitados"],
    }


PIPELINES = {"b4": run_b4, "baseline": run_baseline}


def select(name=None):
    chosen = (name or os.getenv("OCR_PIPELINE") or DEFAULT_PIPELINE).lower()
    is_known = chosen in PIPELINES
    if not is_known:
        raise ValueError(f"OCR_PIPELINE desconhecido: {chosen} (use {', '.join(PIPELINES)})")
    return chosen, PIPELINES[chosen]
