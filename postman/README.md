# Execução via Postman

Coleção e ambiente para exercitar a Intelligent Machine no Postman.

## 1. Suba a stack

```bash
cd ..            # raiz do projeto
docker compose up -d --build
```

## 2. Gere o environment

```bash
./seed-env.sh
# ou: ./seed-env.sh /caminho/para/outra-placa.png
```

Cria `Intelligent-Machine.postman_environment.json` (fora do git) com a placa
de exemplo [`samples/placa-M-01.png`](samples/placa-M-01.png) em base64 e com o
usuário/senha lidos de `AUTH_USERNAME` / `AUTH_PASSWORD` do `.env` da raiz.

## 3. Importe no Postman

- **Collection:** `Intelligent-Machine.postman_collection.json`
- **Environment:** `Intelligent-Machine.postman_environment.json`

Selecione o environment "Intelligent Machine — Local" no canto superior direito.

## 4. Rode

Ordem sugerida (o **Collection Runner** roda tudo nessa ordem):

| # | Requisição | O que faz |
| - | ---------- | --------- |
| 1 | Auth → `GET /v1` | health do gateway (público) |
| 2 | Auth → `POST /v1/auth/login` | login; salva `token` — as demais usam `Bearer {{token}}` |
| 3 | Ativos → `POST /v1/assets` | cadastra o ativo simulado M-01 conectado ao gêmeo (409 se o seed já criou) |
| 4 | Ativos → `GET /v1/assets` | lista os ativos |
| 5 | Ativos → `GET /v1/assets/:code/telemetry` | telemetria ao vivo do gêmeo, classificada (`normal` / `atencao` / `alarme`) |
| 6 | Leituras → `POST /v1/ocr` | envia a placa **sem** `assetCode` (identificação pelo OCR) e com geolocalização; salva `jobId` |
| 7 | Leituras → `GET /v1/ocr/:id` | resultado com URLs assinadas das imagens e o local da foto |
| 8 | Leituras → `GET /v1/ocr?assetCode=` | histórico do ativo |
| 9 | OCR Worker → `GET /health`, `POST /ocr` | leitura isolada no worker (sem login e sem R2) |

## Sobre o R2

O `POST /v1/ocr` arquiva as imagens no Cloudflare R2 (bucket definido em `.env`
por `R2_ORIGINALS_BUCKET` e `R2_PROCESSED_BUCKET`, que podem ser o mesmo). Se o
bucket não existir, o gateway responde **503** — a leitura OCR acontece, só o
arquivamento falha. A pasta **OCR Worker** funciona sem o R2.

## Arquivos

| Arquivo | Versionado | Descrição |
| ------- | ---------- | --------- |
| `Intelligent-Machine.postman_collection.json` | sim | a coleção |
| `Intelligent-Machine.postman_environment.example.json` | sim | environment sem imagem e sem senha real |
| `Intelligent-Machine.postman_environment.json` | não (gitignored) | gerado pelo `seed-env.sh` — base64 da imagem e senha local |
| `seed-env.sh` | sim | preenche o environment com a placa e as credenciais do `.env` |
| `samples/placa-M-01.png` | sim | placa sintética do motor M-01 (lida inteira pelo OCR) |
