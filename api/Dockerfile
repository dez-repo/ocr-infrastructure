# Build context = raiz do monorepo (a API depende da camada local ../storage).
FROM node:lts-slim

WORKDIR /home/api

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Camada de armazenamento (dependência local file:../storage).
COPY storage /home/storage

COPY api/package.json api/package-lock.json /home/api/
RUN npm config set fetch-retries 5 \
    && npm config set fetch-retry-mintimeout 20000 \
    && npm config set fetch-retry-maxtimeout 120000 \
    && npm ci

COPY api/app /home/api/app
RUN mkdir -p /home/api/logs

HEALTHCHECK --interval=30s --timeout=60s --retries=10 \
    CMD curl --silent --fail http://localhost:3000/v1 || exit 1

EXPOSE 3000

CMD ["node", "app/index.js"]
