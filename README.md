# Intelligent Machine

Plataforma de leitura visual de placas de ativos industriais. Recebe a foto da
placa de um ativo, extrai os campos por OCR e arquiva as imagens (original e
processada) no Cloudflare R2.

O projeto é um monorepo com quatro subprojetos isolados, cada um com sua
própria imagem Docker:

| Subprojeto        | Stack                                  | Papel                                                                 |
| ----------------- | -------------------------------------- | --------------------------------------------------------------------- |
| [`web/`](web)               | HTML · Bootstrap 5 · JS puro    | **Front-end** — cadastro de ativos, envio de placas, histórico        |
| [`api/`](api)             | Node 24 · Fastify · ESM         | **Gateway** — cadastro de ativos, delega ao OCR, arquiva no R2, persiste |
| [`ocr-processor/`](ocr-processor) | Python · FastAPI · pytesseract  | **Worker** — pré-processa e lê a placa, devolve texto/campos          |
| [`storage/`](storage)       | Node · `@aws-sdk/client-s3`     | **Camada de armazenamento** — Cloudflare R2                           |

## Fluxo

```
web (Bootstrap) ──fetch──▶ api ──┬──▶ storage (upload original → R2)
                                 ├──▶ ocr-processor (POST /ocr) ─▶ texto + campos + imagem processada
                                 ├──▶ storage (upload processada → R2)
                                 └──▶ mongo (persiste job e ativo)
                          ◀── { id, fields, text, urls }
```

## Subir tudo

```bash
cp .env.example .env   # preencha as credenciais do R2
docker compose up --build
```

O front-end sobe em `http://localhost:8080`, a API em
`http://localhost:3300`, o worker de OCR em `http://localhost:8000`.

> **Pré-requisito de R2:** o bucket precisa existir na conta R2 **antes** do
> primeiro upload (um token escopado a operações de objeto lê/grava, mas não
> cria buckets). `R2_ORIGINALS_BUCKET` e `R2_PROCESSED_BUCKET` podem apontar
> para o **mesmo** bucket — original e processada usam chaves distintas
> (`<assetCode>/<jobId>/original` e `.../processed.png`). O ambiente atual usa
> um único bucket `inteligent-machines`. Sem o bucket, o `POST /v1/ocr` faz a
> leitura por OCR normalmente e falha apenas no arquivamento (`503`).

### Testar o fluxo

```bash
# cadastra um ativo
curl -s -X POST http://localhost:3300/v1/assets \
  -H 'content-type: application/json' \
  -d '{"code":"M-01","type":"Motor elétrico","sector":"Linha 1","manufacturer":"WEG","model":"W22"}'

# leitura pura (sem R2), com uma placa real da sprint-challenge
B64=$(base64 -i ../../sprint-challenge-2-2026/placas/originais/M-01.png)
curl -s -X POST http://localhost:8000/ocr \
  -H 'content-type: application/json' \
  -d "{\"image_base64\":\"$B64\",\"rotation\":0}"

# fluxo completo pelo gateway (requer buckets R2 criados)
curl -s -X POST http://localhost:3300/v1/ocr \
  -H 'content-type: application/json' \
  -d "{\"assetCode\":\"M-01\",\"imageBase64\":\"$B64\"}"
```

## Princípios de código

- Programação funcional com injeção de dependências; sem mutação de estado obscura.
- _Early returns_; condições nomeadas em variáveis booleanas (sem `if` aninhado).
- _Hash maps_ para despacho (status → handler, campo → parser).
- Efeitos colaterais isolados na borda (I/O de rede, storage, banco).
