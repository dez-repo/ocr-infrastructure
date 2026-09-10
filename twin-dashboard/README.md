# twin-dashboard

Dashboard Streamlit do **Forzy Digital Twin**, o ativo simulado da plataforma.

O código vem de [`Nikkas1/forzy-digital-twin-core`](https://github.com/Nikkas1/forzy-digital-twin-core)
(commit `71f109f`), da mesma forma que o [`twin-sensor`](../twin-sensor) traz o
`mock-forzy-api`. Diferenças em relação ao `main` do time:

- `app.py` lê a URL da telemetria de `API_URL` (no `main` ela é fixa em
  `http://localhost:1880/get_s1`, que não existe dentro do container);
- `Dockerfile`, `.dockerignore` e `requirements.txt` vêm da cópia local do
  projeto: ainda não estão publicados no repositório do time.

Por isso o build não clona o repositório: o `main` publicado não tem com o que
instalar as dependências nem como apontar para o sensor. Com o código aqui, o
deploy é reproduzível e não depende do estado do repositório do time.
`gerador_qr.py` e `qrcode_teste.png` (utilitário de QR de teste) ficaram de
fora: o dashboard não os usa.

No `docker-compose.yml` da raiz, `API_URL` aponta para o `twin-sensor`
(contrato `/get_s1`). Assim o dashboard mostra as mesmas leituras que a API
classifica em `GET /v1/assets/:code/telemetry`, e o front-end o embute no
dashboard de cada ativo conectado ao gêmeo (`TWIN_DASHBOARD_URL`).

## Rodar

Na raiz do projeto:

```bash
docker compose up -d --build twin-dashboard
```

Abre em `http://localhost:${TWIN_DASHBOARD_PORT:-8501}`.

## Atualizar com o repositório do time

Copie `app.py` e `pages/` do repositório do time. Depois confira que
`API_URL` continua vindo de `os.getenv("API_URL", ...)`:

```bash
cp <forzy-digital-twin-core>/app.py twin-dashboard/
cp -R <forzy-digital-twin-core>/pages twin-dashboard/
grep -n 'os.getenv("API_URL"' twin-dashboard/app.py
```
