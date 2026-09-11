'use strict';

import { test } from 'node:test';
import assert from 'node:assert/strict';

import { Assets } from '../../app/v1/use-cases/assets.js';

const noopLogger = { trace() {}, warn() {}, error() {} };

const makeOnFinish = () => {
  const calls = [];
  const record = (status) => (payload) => calls.push({ status, payload });
  return {
    calls,
    handler: {
      OK: record('OK'),
      CREATED: record('CREATED'),
      NOT_FOUND: record('NOT_FOUND'),
      CONFLICT: record('CONFLICT'),
      FAILED_DEPENDENCY: record('FAILED_DEPENDENCY'),
      SERVICE_UNAVAILABLE: record('SERVICE_UNAVAILABLE'),
    },
  };
};

const baseDeps = (overrides = {}) => ({
  logger: noopLogger,
  repositories: {
    assets: {
      insertOne: async () => ({}),
      findOne: async () => null,
      find: async () => [],
      updateOne: async () => ({}),
      deleteOne: async () => ({}),
      ...overrides.repository,
    },
    motorForzy: {
      findLatestBySensor: async () => ({ temperatura: 40, velocidade: 0.1, aceleracao: 0.02 }),
      ...overrides.motorForzy,
    },
  },
  services: {
    anomaly: {
      detect: async () => ({ model: 'xgboost', ready: true, isAnomaly: false, anomalies: [] }),
      ...overrides.anomaly,
    },
  },
});

test('createAsset persists a new asset', async () => {
  const inserted = [];
  const { createAsset } = Assets(
    baseDeps({ repository: { insertOne: async (asset) => (inserted.push(asset), {}) } }),
  );
  const { calls, handler } = makeOnFinish();

  await createAsset({
    data: { code: 'M-01', type: 'Motor elétrico', sector: 'Linha 1', manufacturer: 'WEG', model: 'W22' },
    onFinish: handler,
  });

  assert.equal(calls[0].status, 'CREATED');
  assert.equal(calls[0].payload.code, 'M-01');
  assert.equal(inserted[0]._id, 'M-01');
  assert.equal(inserted[0].digitalTwin, false);
});

test('createAsset stores the digital twin connection', async () => {
  const inserted = [];
  const { createAsset } = Assets(
    baseDeps({ repository: { insertOne: async (asset) => (inserted.push(asset), {}) } }),
  );
  const { calls, handler } = makeOnFinish();

  await createAsset({ data: { code: 'M-01', type: 'Motor elétrico', digitalTwin: true }, onFinish: handler });

  assert.equal(inserted[0].digitalTwin, true);
  assert.equal(calls[0].payload.digitalTwin, true);
});

test('createAsset returns CONFLICT when the code already exists', async () => {
  const { createAsset } = Assets(
    baseDeps({ repository: { findOne: async () => ({ _id: 'M-01' }) } }),
  );
  const { calls, handler } = makeOnFinish();

  await createAsset({ data: { code: 'M-01', type: 'Motor elétrico' }, onFinish: handler });

  assert.equal(calls[0].status, 'CONFLICT');
});

test('listAssets maps documents to the public shape', async () => {
  const { listAssets } = Assets(
    baseDeps({
      repository: {
        find: async () => [{ _id: 'M-01', type: 'Motor elétrico', expectedPlateFields: ['potência'] }],
      },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await listAssets({ onFinish: handler });

  assert.equal(calls[0].status, 'OK');
  assert.equal(calls[0].payload[0].code, 'M-01');
  assert.equal(calls[0].payload[0].digitalTwin, false);
});

test('getAsset returns NOT_FOUND when missing', async () => {
  const { getAsset } = Assets(baseDeps());
  const { calls, handler } = makeOnFinish();

  await getAsset({ data: { code: 'missing' }, onFinish: handler });

  assert.equal(calls[0].status, 'NOT_FOUND');
});

test('updateAsset returns NOT_FOUND when missing', async () => {
  const { updateAsset } = Assets(baseDeps());
  const { calls, handler } = makeOnFinish();

  await updateAsset({ data: { code: 'missing', type: 'x' }, onFinish: handler });

  assert.equal(calls[0].status, 'NOT_FOUND');
});

test('deleteAsset removes an existing asset', async () => {
  const deleted = [];
  const { deleteAsset } = Assets(
    baseDeps({
      repository: {
        findOne: async () => ({ _id: 'M-01' }),
        deleteOne: async (query) => (deleted.push(query), {}),
      },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await deleteAsset({ data: { code: 'M-01' }, onFinish: handler });

  assert.equal(calls[0].status, 'OK');
  assert.deepEqual(deleted[0], { _id: 'M-01' });
});

test('getAssetTelemetry returns NOT_FOUND for an unknown asset', async () => {
  const { getAssetTelemetry } = Assets(baseDeps());
  const { calls, handler } = makeOnFinish();

  await getAssetTelemetry({ data: { code: 'missing' }, onFinish: handler });

  assert.equal(calls[0].status, 'NOT_FOUND');
});

test('getAssetTelemetry returns NOT_FOUND when the asset has no digital twin', async () => {
  const { getAssetTelemetry } = Assets(
    baseDeps({ repository: { findOne: async () => ({ _id: 'C-01', digitalTwin: false }) } }),
  );
  const { calls, handler } = makeOnFinish();

  await getAssetTelemetry({ data: { code: 'C-01' }, onFinish: handler });

  assert.equal(calls[0].status, 'NOT_FOUND');
});

test('getAssetTelemetry combines both sensors of the motor with the Node-RED limits', async () => {
  const readingsBySensor = {
    1: { temperatura: 88, velocidade: 0.6, aceleracao: 0.1 },
    2: { temperatura: 80, velocidade: 0.2, aceleracao: 0.1 },
  };
  const { getAssetTelemetry } = Assets(
    baseDeps({
      repository: { findOne: async () => ({ _id: 'M-01', digitalTwin: true }) },
      motorForzy: { findLatestBySensor: async (sensor) => readingsBySensor[sensor] },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await getAssetTelemetry({ data: { code: 'M-01' }, onFinish: handler });

  const { payload } = calls[0];
  assert.equal(calls[0].status, 'OK');
  assert.equal(payload.status, 'alarme');
  assert.equal(payload.readings.temperature, 84);
  assert.equal(payload.levels.temperature, 'alarme');
  assert.deepEqual(payload.sensors.map(({ sensor }) => sensor), [1, 2]);
  assert.deepEqual(payload.alerts, [
    'S1 · Temperatura ALTA: 88',
    'S1 · Velocidade elevada: 0.6',
    'S2 · Temperatura elevada: 80',
  ]);
});

test('getAssetTelemetry raises the XGBoost anomalies as alerts', async () => {
  const anomaly = {
    model: 'xgboost',
    ready: true,
    isAnomaly: true,
    anomalies: [{ sensor: 2, metric: 'temperatura', value: 60, expected: 33.1, score: 9.2 }],
  };
  const { getAssetTelemetry } = Assets(
    baseDeps({
      repository: { findOne: async () => ({ _id: 'M-01', digitalTwin: true }) },
      anomaly: { detect: async () => anomaly },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await getAssetTelemetry({ data: { code: 'M-01' }, onFinish: handler });

  const { payload } = calls[0];
  assert.equal(payload.status, 'atencao');
  assert.deepEqual(payload.alerts, ['Anomalia (XGBoost) S2 · Temperatura: 60 (esperado 33.1)']);
  assert.equal(payload.anomaly.isAnomaly, true);
});

test('getAssetTelemetry keeps working when the anomaly detector is down', async () => {
  const { getAssetTelemetry } = Assets(
    baseDeps({
      repository: { findOne: async () => ({ _id: 'M-01', digitalTwin: true }) },
      anomaly: {
        detect: async () => {
          throw new Error('connect ECONNREFUSED');
        },
      },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await getAssetTelemetry({ data: { code: 'M-01' }, onFinish: handler });

  assert.equal(calls[0].status, 'OK');
  assert.equal(calls[0].payload.anomaly, null);
});

test('getAssetTelemetry maps an unreachable twin to FAILED_DEPENDENCY', async () => {
  const { getAssetTelemetry } = Assets(
    baseDeps({
      repository: { findOne: async () => ({ _id: 'M-01', digitalTwin: true }) },
      motorForzy: {
        findLatestBySensor: async () => {
          throw new Error('connection closed');
        },
      },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await getAssetTelemetry({ data: { code: 'M-01' }, onFinish: handler });

  assert.equal(calls[0].status, 'FAILED_DEPENDENCY');
});
