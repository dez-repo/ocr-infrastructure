# twin-sensor

Sensor **simulado** do ativo que representa o gêmeo digital Forzy. É o
`mock-forzy-api` trazido para dentro do monorepo: responde o mesmo contrato do
sensor real da Forzy, com leituras aleatórias dentro de faixas configuráveis.

```
GET /get_s1  →  { "dados1": { "Velocidade": 0.12, "Aceleração": 0.03, "Temperatura": 41 } }
GET /get_s2  →  { "dados2": { ... } }
GET /v1      →  { "status": "ok" }   (healthcheck)
```

Na stack ele alimenta dois consumidores pela rede interna do Docker:

- a **API** (`TWIN_TELEMETRY_URL=http://twin-sensor:3001/get_s1`), que expõe a
  telemetria classificada em `GET /v1/assets/:code/telemetry`;
- o **dashboard Forzy** (Streamlit), buildado direto do repositório público
  [`Nikkas1/forzy-digital-twin-core`](https://github.com/Nikkas1/forzy-digital-twin-core)
  com `API_URL` apontando para cá.

Trocar pelo sensor real é só apontar `TWIN_TELEMETRY_URL` (e o `API_URL` do
dashboard) para o endpoint `/get_s1` dele.

## Configuração

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `PORT` | `3001` | porta HTTP |
| `SENSOR_TEMPERATURA_MIN` / `_MAX` | `20` / `45` | faixa da temperatura (°C) |
| `SENSOR_VELOCIDADE_MIN` / `_MAX` | `0` / `0.2` | faixa da velocidade de vibração |
| `SENSOR_ACELERACAO_MIN` / `_MAX` | `-0.05` / `0.05` | faixa da aceleração |

O `docker-compose.yml` da raiz alarga as faixas para que a demonstração passe
por estados de **atenção** e **alarme** (mesmos limites do fluxo Node-RED).

## Testes

```bash
npm ci
npm run test:unit
```
