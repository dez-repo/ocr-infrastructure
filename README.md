# Intelligent Machine

Plataforma de leitura visual de placas de ativos industriais, com ponte para o
gêmeo digital **Forzy**. O operador entra com um login simples, fotografa a
placa de um ativo e o sistema:

1. **identifica o ativo pela placa** (OCR) — ou usa o ativo que o operador escolheu;
2. registra **quem leu e onde** a foto foi tirada (geolocalização do aparelho);
3. arquiva as imagens (original e processada) no **Cloudflare R2**;
4. abre o **dashboard do ativo**, com a telemetria ao vivo do gêmeo digital.

## Subprojetos

| Subprojeto | Stack | Papel |
| --- | --- | --- |
| [`web/`](web) | HTML · Bootstrap 5 · JS puro | **Front-end** — login, ativos, leitura de placa, dashboard do ativo, histórico |
| [`api/`](api) | Node 24 · Fastify · ESM | **Gateway** — login, ativos, OCR, R2 e ponte com o gêmeo digital |
| [`ocr-processor/`](ocr-processor) | Python · FastAPI · pytesseract | **Worker** — lê a placa com o pipeline B4 da Sprint 4 (`OCR_PIPELINE`); pesquisa das Sprints 2–4 em [`pesquisa/`](ocr-processor/pesquisa) |
| [`storage/`](storage) | Node · `@aws-sdk/client-s3` | **Armazenamento** — Cloudflare R2 |
| [`twin-sensor/`](twin-sensor) | Node · Fastify | **Sensor simulado** do Forzy (contrato `/get_s1`) |
| [`twin-dashboard/`](twin-dashboard) | Python · Streamlit | **Dashboard Forzy** — código do [repositório do time](https://github.com/Nikkas1/forzy-digital-twin-core), lendo a telemetria pela API; digital twin das Sprints 2–3 em [`pesquisa/`](twin-dashboard/pesquisa) |
| [`node-red/`](node-red) | Node-RED | **Coleta** — fluxo "API Forzy Coleta": lê S1 e S2 a cada 5 s e grava em `Motor_Forzy` |
| [`anomaly-detector/`](anomaly-detector) | Python · XGBoost | **Anomalias** — prevê cada sensor a partir do outro e sinaliza leituras fora do padrão |
| [`maintenance-ai/`](maintenance-ai) | Python · scikit-learn · FastAPI | **Modelos e assistente RAG** das sprints (falhas, anomalias, QML, RAG) e `verificar.py`, que confere os números no CI |

## Arquitetura

```
sensores Forzy S1/S2 (ngrok) ──▶ node-red (a cada 5 s) ──▶ mongodb · Motor_Forzy
                                                              │            │
navegador ── web (login · ativos · ler placa + GPS ·          │            ▼
   │          dashboard do ativo · histórico)                 │   anomaly-detector (XGBoost)
   │ fetch + Bearer token                                     ▼            │
   ▼                                                                       │
api (Fastify) ─┬─▶ mongodb     assets · ocr_jobs · Motor_Forzy (S1 + S2)   │
               ├─▶ anomaly-detector ◀──────────────────────────────────────┘
               ├─▶ ocr-processor   lê a placa
               └─▶ storage ──────▶ Cloudflare R2
twin-dashboard (Streamlit Forzy) ──▶ api (telemetria do M-01)
```

## Ponte com o gêmeo digital Forzy

O projeto [forzy-digital-twin-core](https://github.com/Nikkas1/forzy-digital-twin-core)
é o **ativo simulado**. A integração inteira gira em torno de um contrato só — o
`GET /get_s1` do sensor Forzy:

```json
{ "dados1": { "Velocidade": 0.12, "Aceleração": 0.03, "Temperatura": 41 } }
```

- **`twin-sensor`** responde esse contrato com leituras simuladas (é o
  `mock-forzy-api`). Para usar o sensor real, aponte `TWIN_TELEMETRY_URL` para o
  `/get_s1` dele.
- **API** — `GET /v1/assets/:code/telemetry` lê o sensor para ativos com
  `digitalTwin: true` e classifica cada leitura com os **mesmos limites do fluxo
  Node-RED** que grava a coleção `Motor_Forzy` (temperatura 75/85 °C,
  velocidade 0.5/1.0, aceleração 0.3/0.6 → `normal` / `atencao` / `alarme`).
- **Dashboard Forzy** (Streamlit) — código do repositório do time, com `API_URL`
  apontando para o `twin-sensor` — aparece embutido no dashboard do ativo.
- **Seed** — com `SEED_DEMO_DATA=true`, o motor **M-01** (WEG W22) é cadastrado já
  conectado ao gêmeo no primeiro start.

## Subir tudo

```bash
cp .env.example .env   # preencha APP_SECRET, AUTH_PASSWORD e as credenciais do R2
docker compose up -d --build
```

| Serviço | URL |
| --- | --- |
| Front-end | http://localhost:8080 |
| API | http://localhost:3300/v1 |
| Worker de OCR | http://localhost:8000/health |
| Dashboard Forzy | http://localhost:8501 (`TWIN_DASHBOARD_PORT`) |

Entre com `AUTH_USERNAME` / `AUTH_PASSWORD` do `.env`. Passo a passo em
[ACESSO.md](ACESSO.md); coleção Postman em [postman/](postman).

> **Pré-requisito de R2:** o bucket precisa existir na conta R2 **antes** do
> primeiro upload (um token escopado a operações de objeto lê/grava, mas não
> cria buckets). `R2_ORIGINALS_BUCKET` e `R2_PROCESSED_BUCKET` podem apontar
> para o **mesmo** bucket — original e processada usam chaves distintas
> (`<assetCode>/<jobId>/original` e `.../processed.png`). Sem o bucket, o
> `POST /v1/ocr` faz a leitura por OCR normalmente e falha apenas no
> arquivamento (`503`).

### Testar o fluxo pela API

```bash
# login (todas as rotas de /v1/assets e /v1/ocr exigem o token)
TOKEN=$(curl -s -X POST http://localhost:3300/v1/auth/login \
  -H 'content-type: application/json' \
  -d '{"username":"admin","password":"<AUTH_PASSWORD>"}' | jq -r .token)

# telemetria ao vivo do ativo simulado
curl -s http://localhost:3300/v1/assets/M-01/telemetry -H "authorization: Bearer $TOKEN"

# leitura de placa: ativo identificado pelo OCR + geolocalização do aparelho
B64=$(base64 -i postman/samples/placa-M-01.png)
curl -s -X POST http://localhost:3300/v1/ocr \
  -H 'content-type: application/json' -H "authorization: Bearer $TOKEN" \
  -d "{\"imageBase64\":\"$B64\",\"location\":{\"latitude\":-23.5641,\"longitude\":-46.6524,\"accuracy\":15}}"
```

## Deploy (GitHub Actions)

Mesmo modelo do cardonium-api:

| Workflow | Quando | O que faz |
| --- | --- | --- |
| [`pull_request.yml`](.github/workflows/pull_request.yml) | todo PR | roda [`test.yml`](.github/workflows/test.yml): testes de `api`, `storage`, `twin-sensor` e `ocr-processor` + validação do compose |
| [`release.yml`](.github/workflows/release.yml) | push na `main` | testes → monta o `.env` a partir de secrets/variables → confere com [`scripts/check-env.mjs`](scripts/check-env.mjs) → via SSH: `git pull`, copia o `.env`, [para os containers](scripts/stop-containers.sh) e `docker compose up -d --build` |

**Secrets** (Settings → Secrets and variables → Actions): `SSH_HOST`,
`SSH_USERNAME`, `SSH_KEY`, `APP_SECRET`, `AUTH_USERNAME`, `AUTH_PASSWORD`,
`MONGO_USER`, `MONGO_PASS`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`,
`R2_SECRET_ACCESS_KEY`.

**Variables:** `WEB_API_BASE_URL` e `TWIN_DASHBOARD_URL` (URLs públicas, vistas
pelo navegador), `R2_ORIGINALS_BUCKET`, `R2_PROCESSED_BUCKET`, `FORZY_S1_URL` e
`FORZY_S2_URL` (endpoints reais dos sensores). Opcionais, com padrão:
`DEPLOY_PATH` (`/home/deploy/apps/inteligent-machine`), `MONGO_DB`, `NODE_ENV`,
`LOG_LEVEL`, `AUTH_TOKEN_TTL`, `SEED_DEMO_DATA`, `TWIN_DASHBOARD_PORT`,
`ANOMALY_THRESHOLD`.

**Portas no servidor:** públicas só `8080` (front), `3300` (API) e
`TWIN_DASHBOARD_PORT` (dashboard Forzy) — ponha o proxy TLS na frente delas.
Worker de OCR (`8000`) e editor do Node-RED (`1880`) ficam em `127.0.0.1`; o
Node-RED se acessa por túnel: `ssh -L 1880:127.0.0.1:1880 <servidor>`.

**Servidor:** Docker com o plugin compose, `git` e acesso de leitura ao
repositório (deploy key) — o primeiro deploy clona o projeto em `DEPLOY_PATH`.

> **HTTPS é obrigatório em produção.** Geolocalização (e a câmera, em alguns
> navegadores) só funciona em contexto seguro, e uma página `https` não carrega
> API nem iframe em `http`. Publique front-end, API e dashboard Forzy atrás de um
> proxy com TLS (Caddy, Nginx + Let's Encrypt ou Cloudflare) e use as URLs
> `https://` em `WEB_API_BASE_URL` e `TWIN_DASHBOARD_URL`.

## Princípios de código

- Programação funcional com injeção de dependências; sem mutação de estado obscura.
- _Early returns_; condições nomeadas em variáveis booleanas (sem `if` aninhado).
- _Hash maps_ para despacho (status → handler, campo → parser, métrica → limites).
- Efeitos colaterais isolados na borda (I/O de rede, storage, banco).
