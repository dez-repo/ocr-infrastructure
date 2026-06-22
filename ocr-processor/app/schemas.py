"""Contratos de entrada e saída do worker de OCR."""

from typing import Optional

from pydantic import BaseModel


class OcrRequest(BaseModel):
    image_base64: str
    rotation: float = 0.0


class OcrFields(BaseModel):
    asset_code: Optional[str] = None
    manufacturer: Optional[str] = None
    power: Optional[str] = None
    voltage: Optional[str] = None
    current: Optional[str] = None
    serial: Optional[str] = None


class OcrResponse(BaseModel):
    text: str
    fields: OcrFields
    processed_image_base64: str
