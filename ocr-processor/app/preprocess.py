"""Pré-processamento de imagens de placas de ativos.

Reaproveita o pipeline validado no protótipo da sprint-challenge
(`ocr_prototype.py::preprocessar`): correção de rotação, CLAHE, filtro
bilateral e binarização adaptativa. Funções puras, sem estado global.
"""

import cv2
import numpy as np


def _decode(image_bytes: bytes):
    buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    return cv2.imdecode(buffer, cv2.IMREAD_COLOR)


def _correct_rotation(gray, rotation: float):
    has_rotation = rotation != 0
    if not has_rotation:
        return gray

    height, width = gray.shape
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), -rotation, 1.0)
    return cv2.warpAffine(gray, matrix, (width, height), borderValue=235)


def to_gray(image_bytes: bytes, rotation: float = 0.0):
    """Decodifica, converte para cinza e corrige a rotação informada."""
    image = _decode(image_bytes)

    is_decodable = image is not None
    if not is_decodable:
        raise ValueError("imagem inválida ou ilegível")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return _correct_rotation(gray, rotation)


def preprocess(image_bytes: bytes, rotation: float = 0.0):
    """Devolve a imagem binarizada pronta para OCR (pipeline baseline)."""
    rotated = to_gray(image_bytes, rotation)

    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    contrast = clahe.apply(rotated)

    smoothed = cv2.bilateralFilter(contrast, d=7, sigmaColor=50, sigmaSpace=50)

    return cv2.adaptiveThreshold(
        smoothed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, 10
    )


def encode_png(image) -> bytes:
    ok, buffer = cv2.imencode(".png", image)

    if not ok:
        raise ValueError("falha ao codificar imagem processada")

    return buffer.tobytes()
