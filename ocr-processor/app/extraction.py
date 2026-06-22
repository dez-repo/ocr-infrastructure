"""Leitura OCR e extração de campos da placa.

A extração de campos é dirigida por um *hash map* `campo -> parser`. Cada
parser é uma função pura que recebe o texto bruto e devolve o valor ou
`None`, com saídas antecipadas e sem condicionais aninhadas.
"""

import re

import pytesseract

_TESSERACT_CONFIG = "--psm 6"

# Fabricantes conhecidos do parque de ativos (sprint-challenge).
_KNOWN_MANUFACTURERS = frozenset({"WEG", "SIEMENS", "ABB", "TOSHIBA"})


def _first_group(pattern: str, text: str):
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1) if match else None


def _parse_asset_code(text: str):
    match = re.search(r"\b([MBCP])\s*-?\s*(\d{2})\b", text, re.IGNORECASE)

    if match is None:
        return None

    return f"{match.group(1).upper()}-{match.group(2)}"


def _parse_manufacturer(text: str):
    tokens = re.findall(r"[A-Za-z]{2,}", text)

    for token in tokens:
        upper = token.upper()
        is_known = upper in _KNOWN_MANUFACTURERS
        if is_known:
            return upper

    return None


def _parse_power(text: str):
    return _first_group(r"(\d+(?:[.,]\d+)?)\s*(?:KW|CV)", text)


def _parse_voltage(text: str):
    return _first_group(r"(\d{2,4})\s*V\b", text)


def _parse_current(text: str):
    return _first_group(r"(\d+(?:[.,]\d+)?)\s*A\b", text)


def _parse_serial(text: str):
    for token in re.findall(r"[A-Z0-9]{8,}", text.upper()):
        has_letter = any(ch.isalpha() for ch in token)
        has_digit = any(ch.isdigit() for ch in token)
        is_serial = has_letter and has_digit
        if is_serial:
            return token

    return None


_FIELD_PARSERS = {
    "asset_code": _parse_asset_code,
    "manufacturer": _parse_manufacturer,
    "power": _parse_power,
    "voltage": _parse_voltage,
    "current": _parse_current,
    "serial": _parse_serial,
}


def parse_fields(text: str) -> dict:
    return {field: parse(text) for field, parse in _FIELD_PARSERS.items()}


def extract(binarized_image, ocr=pytesseract.image_to_string) -> dict:
    text = ocr(binarized_image, config=_TESSERACT_CONFIG, lang="eng").strip()
    return {"text": text, "fields": parse_fields(text)}
