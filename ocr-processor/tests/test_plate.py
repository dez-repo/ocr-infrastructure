"""Testes da B4 portada (parser, validação, contrato, fusão) sem o Tesseract."""
import cv2
import numpy as np

from app.pipelines import run_b4, select
from app.plate.b4 import fundir, ler
from app.plate.contract import para_contrato
from app.plate.parser import normalizar_serie, parse_v4
from app.plate.validation import validar

PLACA_MOTOR = """WEG
MOTOR ELETRICO TRIFASICO
COD ATIVO: M-01
MODELO: W22
N SERIE: WG2019004471
POT: 7.5
TENSAO: 380
CORRENTE: 14.2"""


def test_parser_reads_labelled_motor_plate():
    campos = parse_v4(PLACA_MOTOR)

    assert campos["fabricante"] == "WEG"
    assert campos["codigo"] == "M-01"
    assert campos["serie"] == "WG2019004471"
    assert (campos["campo_1"], campos["campo_2"], campos["campo_3"]) == ("7.5", "380", "14.2")


def test_parser_tolerates_blurred_labels():
    campos = parse_v4(PLACA_MOTOR.replace("MODELO", "MOOELO").replace("COD ATIVO", "COO ATIVO"))

    assert campos["codigo"] == "M-01"
    assert campos["modelo"] == "W22"


def test_serial_is_rebuilt_from_manufacturer_prefix_or_dropped():
    # "SI" lido como "1": a serie e reconstruida pela sigla do fabricante
    assert normalizar_serie("12022004471", "SIEMENS") == "SI2022004471"
    # sem fabricante e sem sigla legivel o campo fica vazio (o parser nao chuta)
    assert normalizar_serie("12022004471", "") == ""


def test_validation_drops_values_that_break_domain_rules():
    campos, motivos = validar({"codigo": "M-01", "fabricante": "WEG", "serie": "SI2019004471",
                               "campo_1": "7.5", "campo_2": "385", "campo_3": "14.2"})

    assert campos["serie"] == ""
    assert campos["campo_2"] == ""
    assert len(motivos) == 2


def test_fusion_keeps_weighted_winner_and_its_support():
    final, suporte = fundir([{"codigo": "M-01"}, {"codigo": "M-07"}, {"codigo": "M-01"}],
                            [1.0, 1.0, 2.0])

    assert final["codigo"] == "M-01"
    assert suporte["codigo"] == 0.75


def test_contract_maps_numeric_fields_by_asset_type():
    motor = para_contrato({"codigo": "M-01", "campo_1": "7.5", "campo_2": "380", "campo_3": "14.2"})
    painel = para_contrato({"codigo": "P-02", "campo_1": "440", "campo_2": "630", "campo_3": "IP54"})
    bomba = para_contrato({"codigo": "B-03", "campo_1": "120"})

    assert (motor["power"], motor["voltage"], motor["current"]) == ("7.5", "380", "14.2")
    assert (painel["power"], painel["voltage"], painel["current"]) == (None, "440", "630")
    assert bomba["power"] is None and bomba["asset_code"] == "B-03"


def test_b4_reads_with_injected_ocr():
    imagem = np.full((300, 600), 235, dtype=np.uint8)
    resultado = ler(imagem, ocr=lambda im, psm: (PLACA_MOTOR, 90.0))

    assert resultado["campos"]["codigo"] == "M-01"
    assert resultado["rejeitados"] == []


def test_run_b4_returns_contract_shape():
    falso = {"campos": {"codigo": "M-01", "fabricante": "WEG"}, "texto": "WEG",
             "dica_tipo": "M", "rejeitados": ["x"], "imagem": np.zeros((2, 2), np.uint8)}
    png = cv2.imencode(".png", np.full((4, 4), 200, np.uint8))[1].tobytes()
    saida = run_b4(png, 0.0, read=lambda g: falso)

    assert saida["fields"]["asset_code"] == "M-01"
    assert saida["review"] == ["x"]


def test_pipeline_selection_defaults_to_b4_and_rejects_unknown(monkeypatch):
    monkeypatch.delenv("OCR_PIPELINE", raising=False)
    assert select()[0] == "b4"
    assert select("baseline")[0] == "baseline"

    try:
        select("c4")
        assert False, "deveria falhar"
    except ValueError:
        pass
