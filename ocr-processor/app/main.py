"""Worker de OCR — recebe a imagem da placa e devolve texto, campos e a
imagem processada. Chamado pela API gateway da Intelligent Machine."""

import base64
import binascii

from fastapi import FastAPI, HTTPException

from .extraction import extract
from .preprocess import encode_png, preprocess
from .schemas import OcrRequest, OcrResponse

app = FastAPI(title="Intelligent Machine OCR Processor", version="0.1.0")


def _decode_base64(value: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=422, detail="image_base64 inválido")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ocr", response_model=OcrResponse)
def run_ocr(request: OcrRequest):
    image_bytes = _decode_base64(request.image_base64)

    is_empty = len(image_bytes) == 0
    if is_empty:
        raise HTTPException(status_code=422, detail="imagem vazia")

    try:
        binarized = preprocess(image_bytes, rotation=request.rotation)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))

    result = extract(binarized)
    processed_png = encode_png(binarized)

    return OcrResponse(
        text=result["text"],
        fields=result["fields"],
        processed_image_base64=base64.b64encode(processed_png).decode("ascii"),
    )
