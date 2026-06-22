# ocr-processor

Worker de OCR de placas de ativos industriais. Reaproveita o pipeline validado
no protótipo da `sprint-challenge` (correção de rotação → CLAHE → filtro
bilateral → binarização adaptativa) e lê a placa com **Tesseract** via
`pytesseract`. É chamado pela [API gateway](../api).

## API

### `GET /health`

```json
{ "status": "ok" }
```

### `POST /ocr`

Entrada:

```json
{ "image_base64": "<png/jpg em base64>", "rotation": 0.0 }
```

Saída:

```json
{
  "text": "WEG W22 ...",
  "fields": {
    "asset_code": "M-01",
    "manufacturer": "WEG",
    "power": "7,5",
    "voltage": "220",
    "current": "42.5",
    "serial": "WG2024118872"
  },
  "processed_image_base64": "<png binarizado em base64>"
}
```

A extração de campos é dirigida por um _hash map_ `campo -> parser` em
[`app/extraction.py`](app/extraction.py); cada parser é uma função pura.

## Rodar local

```bash
docker build -t intelligent-machine-ocr .
docker run -p 8000:8000 intelligent-machine-ocr
```

## Testes

```bash
pip install -r requirements.txt pytest
pytest
```
