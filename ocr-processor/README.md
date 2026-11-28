# ocr-processor

Worker de OCR de placas de ativos industriais, chamado pela
[API gateway](../api). Lê a placa com **Tesseract** via `pytesseract`.

## Pipelines (`OCR_PIPELINE`)

| Valor | Origem | Teste de 30 imagens (acurácia por campo) |
|---|---|---|
| `b4` (padrão) | Sprint 4: híbrido CV + OCR refinado ([`app/plate`](app/plate)) | 75,7%, 9 erros e o resto abstenção |
| `baseline` | Sprint 2: rotação → CLAHE → bilateral → binarização adaptativa | 35,2% |

A `b4` faz o seguinte:

1. Mede a nitidez da imagem.
2. Gera variantes de pré-processamento: as 3 da Sprint 3, deconvolução de Wiener quando falta nitidez, e black-hat + CLAHE.
3. Roda o Tesseract em vários PSM.
4. Interpreta cada leitura com o parser v4, que casa rótulos por Levenshtein e reconstrói a série pela sigla do fabricante.
5. Funde as leituras com voto ponderado pela confiança ao quadrado, exigindo suporte mínimo de 0,40.
6. Valida por regras de domínio: tensões IEC 60038, grau IP pela IEC 60529, coerência entre corrente, potência e tensão, e formato da série. Valor que viola uma regra vira campo vazio, e o motivo vai em `review`.

O código foi portado sem mudar parâmetros. Nas 30 imagens do conjunto de teste ele devolve os mesmos campos que o protótipo da Sprint 4.

## API

### `GET /health`

```json
{ "status": "ok", "pipeline": "b4" }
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
  "processed_image_base64": "<png binarizado em base64>",
  "pipeline": "b4",
  "review": ["serie='SI2019004471': prefixo nao corresponde a WEG (WG)"]
}
```

`pipeline` e `review` são extras opcionais; a API usa só `text`, `fields` e
`processed_image_base64`. Na `b4`, os três campos numéricos dependem do tipo
do ativo ([`app/plate/contract.py`](app/plate/contract.py)):

- **Motor (M):** potência, tensão e corrente.
- **Compressor (C):** potência.
- **Painel (P):** tensão e corrente.
- **Bomba (B):** vazão, pressão e rotação, que não existem no contrato e ficam de fora.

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
