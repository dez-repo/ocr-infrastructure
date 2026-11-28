/**
 * Coleta as leituras dos sensores da API Forzy (https://forzynoite.onrender.com).
 *
 * Run with:
 *   FORZY_API_KEY=... node scripts/collect-forzy.mjs [--tag M-01] [--historico 50] [--intervalo 10]
 *
 *   --tag        lê só esse equipamento (repetível); sem ele, lê todas as tags
 *                de /v1/equipamentos/tags
 *   --historico  em vez da leitura atual, traz as últimas N leituras de cada tag
 *   --intervalo  repete a coleta a cada N segundos (Ctrl+C para parar)
 *
 * Cada leitura sai como uma linha JSON no stdout (`> leituras.jsonl` para
 * gravar); logs e erros vão para o stderr. A API roda no plano gratuito do
 * Render, que dorme sem tráfego: o primeiro pedido pode levar ~1 min, por isso
 * o timeout é longo e há novas tentativas. Sem dependências (fetch do Node 18+).
 */

import { parseArgs } from 'node:util';
import { env, exit, stderr, stdout } from 'node:process';
import { setTimeout as sleep } from 'node:timers/promises';

const DEFAULT_BASE_URL = 'https://forzynoite.onrender.com';
const REQUEST_TIMEOUT_MS = 90_000;
const MAX_ATTEMPTS = 3;
const RETRY_DELAY_MS = 5_000;

const log = (message) => stderr.write(`collect-forzy: ${message}\n`);

const readOptions = () => {
  const { values } = parseArgs({
    options: {
      tag: { type: 'string', multiple: true, default: [] },
      historico: { type: 'string' },
      intervalo: { type: 'string' },
    },
  });

  return {
    baseUrl: (env.FORZY_API_URL ?? DEFAULT_BASE_URL).replace(/\/+$/, ''),
    apiKey: env.FORZY_API_KEY,
    tags: values.tag,
    historySize: values.historico ? Number(values.historico) : undefined,
    intervalSeconds: values.intervalo ? Number(values.intervalo) : undefined,
  };
};

/** Erros 4xx (chave errada, tag inexistente) não melhoram com nova tentativa. */
const isRetryable = (status) => status === undefined || status >= 500 || status === 429;

const createClient = ({ baseUrl, apiKey, fetchFn = fetch }) => {
  const getOnce = async (path) => {
    const response = await fetchFn(`${baseUrl}${path}`, {
      headers: { 'X-API-Key': apiKey, Accept: 'application/json' },
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
    const body = await response.json().catch(() => null);
    const failed = !response.ok;
    if (failed) {
      const error = new Error(`GET ${path} -> ${response.status} ${JSON.stringify(body)}`);
      error.status = response.status;
      throw error;
    }
    return body;
  };

  const get = async (path, attempt = 1) => {
    try {
      return await getOnce(path);
    } catch (err) {
      const shouldGiveUp = attempt >= MAX_ATTEMPTS || !isRetryable(err.status);
      if (shouldGiveUp) throw err;
      log(`${err.message} - nova tentativa ${attempt + 1}/${MAX_ATTEMPTS}`);
      await sleep(RETRY_DELAY_MS);
      return get(path, attempt + 1);
    }
  };

  return {
    listTags: () => get('/v1/equipamentos/tags'),
    currentReading: (tag) => get(`/v1/sensores/${encodeURIComponent(tag)}/leitura-atual`),
    history: (tag, n) => get(`/v1/sensores/${encodeURIComponent(tag)}/historico?n=${n}`),
  };
};

/** Lê uma tag; uma tag com falha vira log e não derruba a coleta das outras. */
const collectTag = async (client, tag, historySize) => {
  try {
    const result = historySize
      ? await client.history(tag, historySize)
      : await client.currentReading(tag);
    return [result].flat();
  } catch (err) {
    log(`tag ${tag}: ${err.message}`);
    return [];
  }
};

const collectOnce = async (client, { tags, historySize }) => {
  const targetTags = tags.length > 0 ? tags : await client.listTags();
  const readings = await Promise.all(targetTags.map((tag) => collectTag(client, tag, historySize)));
  const collectedAt = new Date().toISOString();
  return readings.flat().map((reading) => ({ ...reading, coletado_em: collectedAt }));
};

const writeReadings = (readings) =>
  readings.forEach((reading) => stdout.write(`${JSON.stringify(reading)}\n`));

const main = async () => {
  const options = readOptions();
  const isMissingKey = !options.apiKey;
  if (isMissingKey) {
    log('defina FORZY_API_KEY (a API responde 401 sem o header X-API-Key)');
    return exit(1);
  }

  const client = createClient(options);
  const runOnce = async () => {
    const readings = await collectOnce(client, options);
    writeReadings(readings);
    log(`${readings.length} leitura(s) coletada(s)`);
  };

  await runOnce();
  const isPolling = options.intervalSeconds > 0;
  if (!isPolling) return;

  for (;;) {
    await sleep(options.intervalSeconds * 1000);
    await runOnce().catch((err) => log(err.message));
  }
};

main().catch((err) => {
  log(err.message);
  exit(1);
});
