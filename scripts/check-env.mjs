/**
 * Confere um arquivo `.env` contra as variáveis que a stack exige para subir.
 *
 * Run with: node scripts/check-env.mjs [caminho-do-.env]
 *
 * O release monta o `.env` de produção linha a linha e só depois derruba os
 * containers do servidor. Um nome sem valor falha o deploy aqui, antes de
 * encostar no servidor, em vez de subir uma API que só descobre a falta no
 * primeiro pedido que precisar dela. Sem dependências: o job de deploy não
 * instala node_modules.
 */

import { readFileSync } from 'node:fs';
import { argv, exit, stderr, stdout } from 'node:process';

export const REQUIRED_ENV_VARIABLES = [
  'APP_SECRET',
  'AUTH_USERNAME',
  'AUTH_PASSWORD',
  'MONGO_USER',
  'MONGO_PASS',
  'MONGO_HOST',
  'MONGO_PORT',
  'MONGO_DB',
  'OCR_JOBS_COLLECTION',
  'ASSETS_COLLECTION',
  'MOTOR_FORZY_COLLECTION',
  'OCR_PROCESSOR_URL',
  'TWIN_TELEMETRY_URL',
  'R2_ACCOUNT_ID',
  'R2_ACCESS_KEY_ID',
  'R2_SECRET_ACCESS_KEY',
  'R2_ORIGINALS_BUCKET',
  'R2_PROCESSED_BUCKET',
  'WEB_API_BASE_URL',
  'TWIN_DASHBOARD_URL',
  'FORZY_S1_URL',
  'FORZY_S2_URL',
];

/**
 * Só o suficiente do formato para saber se um nome tem valor: `NOME=valor`,
 * ignorando comentários e linhas vazias. Não expande nem interpreta o valor.
 */
const parseEnvFile = (contents) =>
  Object.fromEntries(
    contents
      .split(/\r?\n/)
      .filter((line) => !line.trimStart().startsWith('#'))
      .map((line) => line.match(/^\s*([\w.-]+)\s*=\s*(.*)$/))
      .filter(Boolean)
      .map(([, name, rawValue]) => [name, rawValue.trim().replace(/^(['"])(.*)\1$/, '$2')]),
  );

const readEnvFile = (path) => {
  try {
    return readFileSync(path, 'utf8');
  } catch (err) {
    stderr.write(`check-env: could not read ${path} - ${err.message}\n`);
    return exit(1);
  }
};

const [, , envPath = '.env'] = argv;

const variables = parseEnvFile(readEnvFile(envPath));
const missing = REQUIRED_ENV_VARIABLES.filter((name) => !variables[name]);

const hasMissing = missing.length > 0;
if (hasMissing) {
  stderr.write(`check-env: ${envPath} is missing ${missing.length} required variable(s):\n`);
  missing.forEach((name) => stderr.write(`  - ${name}\n`));
  exit(1);
}

stdout.write(`check-env: ${envPath} has all ${REQUIRED_ENV_VARIABLES.length} required variables\n`);
