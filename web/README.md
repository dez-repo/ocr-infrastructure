# web

Front-end da Intelligent Machine. HTML + Bootstrap 5 + JavaScript puro, sem
build step — servido por [nginx](Dockerfile). Fala com a [API gateway](../api)
via `fetch`, sempre com o token do login (`Authorization: Bearer …`).

## Páginas

| Página | Rota | O que faz |
| --- | --- | --- |
| Login | `login.html` | login simples; guarda o token e volta para a página pedida |
| Início | `index.html` | atalhos para as telas e para o ativo simulado (M-01) |
| Ler Placa | `ocr.html` | foto da placa + **geolocalização do aparelho**; identifica o ativo pela placa e leva ao dashboard |
| Ativos | `assets.html` | cadastro de máquinas (CRUD sobre `/v1/assets`), com a chave **Conectado ao Digital Twin Forzy** |
| Dashboard do ativo | `dashboard.html?code=M-01` | telemetria ao vivo (cards, estado, gráfico), dashboard Forzy embutido e últimas leituras |
| Histórico | `history.html` | leituras processadas: operador, forma de identificação e local da foto |

Todas as páginas, menos o login, redirecionam para `login.html` sem sessão
válida; um `401` da API encerra a sessão.

### Fluxo de leitura

1. Em **Ler Placa**, o ativo começa em *Identificar pela placa (automático)* —
   o OCR lê o `asset_code` da placa. Também dá para escolher um ativo
   cadastrado ou digitar um código.
2. Ao escolher a foto, a página pede a **localização do aparelho**
   (`navigator.geolocation`) e envia junto com a leitura.
3. O resultado mostra os campos, as imagens e o local; o botão
   **Abrir dashboard do ativo** leva à telemetria do gêmeo digital. Se o
   código lido não estiver cadastrado, oferece o cadastro já preenchido.

> **HTTPS:** navegadores só liberam geolocalização (e, em alguns casos, a
> câmera) em contexto seguro — `https://` ou `localhost`. Em produção, sirva o
> front-end, a API e o dashboard Forzy atrás de TLS.

## Configuração

`config.js` define duas URLs **vistas pelo navegador**:

| Variável | Padrão | Uso |
| --- | --- | --- |
| `API_BASE_URL` | `http://localhost:3300` | gateway |
| `TWIN_DASHBOARD_URL` | `http://localhost:8501` | dashboard Forzy (iframe e link) |

- **Fora do Docker:** edite `config.js` direto ou sirva a pasta com qualquer
  servidor estático (`npx serve .`).
- **Via Docker:** o container gera `config.js` no start a partir de
  `config.js.template`, com as variáveis de ambiente acima.

## Rodar local

Via `docker compose` na raiz do projeto (recomendado — sobe tudo junto):

```bash
docker compose up -d --build
```

Acesse `http://localhost:8080`.
