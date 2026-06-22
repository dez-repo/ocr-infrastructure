"""Testes dos parsers de campo (funções puras, sem o binário do Tesseract)."""

from app.extraction import parse_fields


def test_parses_a_well_read_plate():
    text = "WEG W22\nMOTOR M-01\n220 V  380V\n42.5 A\n7,5 kW\nWG2024118872"
    fields = parse_fields(text)

    assert fields["manufacturer"] == "WEG"
    assert fields["asset_code"] == "M-01"
    assert fields["voltage"] == "220"
    assert fields["current"] == "42.5"
    assert fields["power"] == "7,5"
    assert fields["serial"] == "WG2024118872"


def test_unknown_fields_are_none():
    fields = parse_fields("texto sem nenhum campo reconhecível")

    assert fields["manufacturer"] is None
    assert fields["asset_code"] is None
    assert fields["serial"] is None


def test_asset_code_tolerates_ocr_spacing():
    assert parse_fields("ATIVO P 02")["asset_code"] == "P-02"
