# Acesso rápido

## 1. Subir o projeto

```bash
cd /Users/filipe/fiap/inteligent-machine
docker compose up -d --build
```

Na primeira vez leva alguns minutos (imagens do OCR e do dashboard Forzy).
Depois, `docker compose up -d` sobe tudo em segundos.

## 2. Entrar

Abra **http://localhost:8080** e entre com `AUTH_USERNAME` / `AUTH_PASSWORD`
do seu `.env`.

## 3. Usar

1. **Ler Placa** → tire ou escolha a foto da placa (o navegador pede a
   localização — permita). Com *Identificar pela placa*, o OCR descobre o
   ativo sozinho.
2. **Abrir dashboard do ativo** → telemetria ao vivo do gêmeo digital (motor
   M-01), gráfico, estado do motor e o dashboard Forzy embutido.
3. **Ativos** → cadastre máquinas e ligue *Conectado ao Digital Twin Forzy*.
4. **Histórico** → quem leu, como o ativo foi identificado e onde a foto foi
   tirada.

## Endereços

| O quê | Link |
| --- | --- |
| 🖥️ **App (front-end)** | **http://localhost:8080** |
| ⚙️ API | http://localhost:3300/v1 |
| 🔎 Worker de OCR | http://localhost:8000/health |
| 🌀 Dashboard Forzy | http://localhost:8501 (ou a porta de `TWIN_DASHBOARD_PORT`) |

## Checar / parar

```bash
docker compose ps     # serviços healthy/running
docker compose stop   # parar (os dados do Mongo ficam em ./mongo-volume)
```

## Problemas comuns

| Sintoma | Causa provável |
| --- | --- |
| Volta sempre para o login | senha errada, sessão expirada ou `APP_SECRET` alterado — entre de novo |
| "Sem localização (… HTTPS)" | geolocalização só funciona em `https://` ou `localhost` |
| Dashboard Forzy não abre | porta 8501 ocupada — use `TWIN_DASHBOARD_PORT=8502` e `TWIN_DASHBOARD_URL=http://localhost:8502` no `.env` |
| "Sem sinal do gêmeo digital" | `twin-sensor` fora do ar — `docker compose up -d twin-sensor` |
| Leitura retorna 503 | bucket do R2 não configurado — veja o [README](README.md) |
