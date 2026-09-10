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
