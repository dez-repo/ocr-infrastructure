# Intelligent Machine

Plataforma de leitura visual de placas de ativos industriais. Recebe a foto da
placa de um ativo, extrai os campos por OCR e arquiva as imagens (original e
processada) no Cloudflare R2.

O projeto é um monorepo com três subprojetos isolados, cada um com sua própria
imagem Docker:

| Subprojeto        | Stack                                  | Papel                                                                 |
| ----------------- | -------------------------------------- | --------------------------------------------------------------------- |
| [`api/`](api)             | Node 24 · Fastify · ESM         | **Gateway** — recebe a imagem, delega ao OCR, arquiva no R2, persiste |
| [`ocr-processor/`](ocr-processor) | Python · FastAPI · pytesseract  | **Worker** — pré-processa e lê a placa, devolve texto/campos          |
| [`storage/`](storage)       | Node · `@aws-sdk/client-s3`     | **Camada de armazenamento** — Cloudflare R2                           |

## Fluxo

```
cliente ──POST /v1/ocr──▶ api ──┬──▶ storage (upload original → R2)
                                ├──▶ ocr-processor (POST /ocr) ─▶ texto + campos + imagem processada
                                ├──▶ storage (upload processada → R2)
                                └──▶ mongo (persiste o job)
                         ◀── { id, fields, text, urls }
```

## Subir tudo

```bash
cp .env.example .env   # preencha as credenciais do R2
docker compose up --build
```

A API sobe em `http://localhost:3000`, o worker de OCR em `http://localhost:8000`.

## Princípios de código

- Programação funcional com injeção de dependências; sem mutação de estado obscura.
- _Early returns_; condições nomeadas em variáveis booleanas (sem `if` aninhado).
- _Hash maps_ para despacho (status → handler, campo → parser).
- Efeitos colaterais isolados na borda (I/O de rede, storage, banco).
