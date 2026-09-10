# web

Front-end da Intelligent Machine. HTML + Bootstrap 5 + JavaScript puro, sem
build step — servido por [nginx](Dockerfile). Fala diretamente com a
[API gateway](../api) via `fetch`.

## Páginas

| Página | Rota | O que faz |
| --- | --- | --- |
| Início | `index.html` | landing com atalhos para as 3 telas |
| Ativos | `assets.html` | cadastro de máquinas/motores (CRUD sobre `/v1/assets`) |
| Ler Placa | `ocr.html` | escolhe um ativo, envia a foto e mostra os campos extraídos |
| Histórico | `history.html` | lista as leituras já processadas, com filtro por ativo |

Na tela **Ler Placa**, o ativo pode ser escolhido entre os já cadastrados ou
digitado livremente (opção "Outro") — útil quando a máquina ainda não foi
cadastrada mas o operador quer ler a placa mesmo assim.

## Configuração

`config.js` define `window.API_BASE_URL`, lido por [`js/api.js`](js/api.js).

- **Fora do Docker:** edite `config.js` direto, ou sirva a pasta com
  qualquer servidor estático (`npx serve .`, por exemplo).
- **Via Docker:** o container gera `config.js` no start a partir de
  `config.js.template`, usando a variável de ambiente `API_BASE_URL`
  (default `http://localhost:3300`). Como o JS roda no navegador do host,
  não na rede interna do Docker, essa URL deve ser a porta **publicada**
  da API, não o hostname interno `api`.

## Rodar local

```bash
docker build -t intelligent-machine-web .
docker run -p 8080:80 -e API_BASE_URL=http://localhost:3300 intelligent-machine-web
```

Ou, via `docker-compose` na raiz do projeto (recomendado — já sobe junto com
a API, o worker de OCR e o Mongo):

```bash
docker compose up --build
```

Acesse `http://localhost:8080`.
