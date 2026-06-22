# intelligent-machine-api

Gateway da Intelligent Machine. Construído sobre o template `fflagz-auth`
(Fastify + ESM + injeção de dependências em camadas:
`routes → controller → use-case → repository/services`). Recebe a foto de uma
placa, delega a leitura ao [`ocr-processor`](../ocr-processor), arquiva as
imagens no R2 pela [camada de armazenamento](../storage) e persiste o job no
MongoDB.

## Endpoints (`/v1`)

### `POST /v1/ocr` — recebe a placa

```json
{
  "assetCode": "M-01",
  "imageBase64": "<png/jpg em base64>",
  "contentType": "image/png",
  "rotation": 0
}
```

`201 Created`:

```json
{
  "id": "uuid",
  "assetCode": "M-01",
  "status": "completed",
  "fields": { "asset_code": "M-01", "manufacturer": "WEG", "...": null },
  "text": "WEG W22 ..."
}
```

### `GET /v1/ocr/:id` — consulta o resultado

`200 OK` devolve os campos lidos e URLs assinadas (R2) das imagens original e
processada.

## Camadas

```
app/
├── index.js              bootstrap (Fastify + DI)
├── config/               env, mongo (simple-connection), storage R2
├── lib/                  responseHandler (hash map status -> HTTP)
├── services/             ocr (HTTP) + storage (R2)
└── v1/
    ├── routes.js
    ├── controller/       adapta req/reply -> use-case
    ├── use-cases/        orquestra o fluxo (efeitos isolados na borda)
    ├── repository/       coleção ocr_jobs
    └── schemas/          validação de entrada
```

## Testes

```bash
npm test
```
