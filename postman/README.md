# Execução via Postman

Coleção e ambiente para exercitar a Intelligent Machine no Postman.

## 1. Suba a stack

```bash
cd ..            # raiz do projeto
docker compose up -d
```

Aguarde os 3 serviços ficarem `healthy`:

```bash
docker compose ps
```

A API responde em `http://localhost:3300`, o worker de OCR em `http://localhost:8000`.

## 2. Gere o environment (com a imagem da placa embutida)

```bash
./seed-env.sh
# ou: ./seed-env.sh /caminho/para/outra-placa.png
```

Isso cria `Intelligent-Machine.postman_environment.json` com `imageBase64`
preenchido (a placa de referência M-01 por padrão).

## 3. Importe no Postman

- **Collection:** `Intelligent-Machine.postman_collection.json`
- **Environment:** `Intelligent-Machine.postman_environment.json` (gerado no passo 2)

Selecione o environment "Intelligent Machine — Local" no canto superior direito.

## 4. Rode

Ordem sugerida:

| # | Requisição | O que faz |
| - | ---------- | --------- |
| 1 | OCR Worker → `GET /health` | confirma o worker no ar |
| 2 | OCR Worker → `POST /ocr` | **leitura OCR isolada** (não depende do R2) — retorna `text`, `fields` e a imagem processada |
| 3 | API Gateway → `GET /v1` | health do gateway |
| 4 | API Gateway → `POST /v1/ocr` | fluxo completo; salva `jobId` no environment automaticamente |
| 5 | API Gateway → `GET /v1/ocr/:id` | consulta o job e devolve URLs assinadas das imagens |

> Você também pode rodar tudo de uma vez pelo **Collection Runner**.

## Sobre o R2 (passos 4 e 5)

O `POST /v1/ocr` faz a leitura por OCR e arquiva as imagens no Cloudflare R2.
O ambiente atual usa o bucket **`inteligent-machines`** (definido em `.env` via
`R2_ORIGINALS_BUCKET` e `R2_PROCESSED_BUCKET`, que apontam para o mesmo bucket —
original e processada usam chaves distintas). Com o bucket no lugar, o passo 4
retorna **201** e o passo 5 devolve URLs assinadas das imagens. Caso o bucket não
exista, o gateway responde **503** (a leitura OCR ocorre, só o arquivamento falha);
o **passo 2 (OCR Worker direto) funciona sem o R2**.

## Arquivos

| Arquivo | Versionado | Descrição |
| ------- | ---------- | --------- |
| `Intelligent-Machine.postman_collection.json` | sim | a coleção |
| `Intelligent-Machine.postman_environment.example.json` | sim | environment com `imageBase64` vazio |
| `Intelligent-Machine.postman_environment.json` | não (gitignored) | gerado pelo `seed-env.sh`, contém o base64 da imagem |
| `seed-env.sh` | sim | preenche o environment com o base64 de uma placa |
