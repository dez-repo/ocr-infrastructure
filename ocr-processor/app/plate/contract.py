"""Traduz o registro de 7 campos da B4 para os campos do contrato POST /ocr.

Os tres campos numericos mudam de significado conforme o tipo do ativo
(letra do codigo ou dica lida na placa). So potencia, tensao e corrente
existem no contrato; vazao, pressao e rotacao ficam de fora.
"""
NUMERICOS_POR_TIPO = {
    "M": {"power": "campo_1", "voltage": "campo_2", "current": "campo_3"},
    "C": {"power": "campo_1"},
    "P": {"voltage": "campo_1", "current": "campo_2"},
    "B": {},
}


def _ou_none(valor):
    return valor or None


def para_contrato(campos: dict, dica_tipo: str = "") -> dict:
    tipo = (campos.get("codigo") or "")[:1] or dica_tipo
    numericos = NUMERICOS_POR_TIPO.get(tipo, {})
    base = {
        "asset_code": _ou_none(campos.get("codigo")),
        "manufacturer": _ou_none(campos.get("fabricante")),
        "serial": _ou_none(campos.get("serie")),
        "power": None,
        "voltage": None,
        "current": None,
    }
    return {**base, **{k: _ou_none(campos.get(origem)) for k, origem in numericos.items()}}
