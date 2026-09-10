'use strict';

import { test } from 'node:test';
import assert from 'node:assert/strict';

import { Ocr } from '../../app/v1/use-cases/ocr.js';

const noopLogger = { trace() {}, warn() {}, error() {} };

// Coletor das respostas semânticas emitidas pelo use-case.
const makeOnFinish = () => {
  const calls = [];
  const record = (status) => (payload) => calls.push({ status, payload });
  return {
    calls,
    handler: {
      OK: record('OK'),
      CREATED: record('CREATED'),
      NOT_FOUND: record('NOT_FOUND'),
      FAILED_DEPENDENCY: record('FAILED_DEPENDENCY'),
      SERVICE_UNAVAILABLE: record('SERVICE_UNAVAILABLE'),
    },
  };
};

const ocrResult = (fields = { asset_code: 'M-01' }) => async () => ({
  text: 'WEG M-01',
  fields,
  processed_image_base64: 'cHJvYw==',
});

const baseDeps = (overrides = {}) => ({
  logger: noopLogger,
  randomUUID: () => 'job-123',
  repositories: {
    ocrJobs: {
      insertOne: async () => ({}),
      findOne: async () => null,
      find: async () => [],
      ...overrides.repository,
    },
  },
  services: {
    ocr: {
      process: ocrResult(),
      ...overrides.ocr,
    },
    storage: {
      uploadOriginal: async () => ({}),
      uploadProcessed: async () => ({}),
      signOriginal: async () => 'signed-original',
      signProcessed: async () => 'signed-processed',
      ...overrides.storage,
    },
  },
});

const plate = (extra = {}) => ({ imageBase64: 'aW1n', contentType: 'image/png', rotation: 0, ...extra });

test('processPlate uploads, calls OCR and persists the job', async () => {
  const uploads = [];
  const inserted = [];
  const { processPlate } = Ocr(
    baseDeps({
      storage: {
        uploadOriginal: async (a) => (uploads.push(['original', a]), {}),
        uploadProcessed: async (a) => (uploads.push(['processed', a]), {}),
      },
      repository: { insertOne: async (job) => (inserted.push(job), {}) },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await processPlate({ data: plate({ assetCode: 'M-01' }), onFinish: handler });

  assert.equal(calls[0].status, 'CREATED');
  assert.equal(calls[0].payload.id, 'job-123');
  assert.deepEqual(calls[0].payload.fields, { asset_code: 'M-01' });
  assert.equal(uploads.length, 2);
  assert.equal(inserted[0]._id, 'job-123');
  assert.equal(inserted[0].originalKey, 'M-01/job-123/original');
  assert.equal(inserted[0].processedKey, 'M-01/job-123/processed.png');
});

test('processPlate identifies the asset from the plate when no code is given', async () => {
  const inserted = [];
  const { processPlate } = Ocr(baseDeps({ repository: { insertOne: async (job) => (inserted.push(job), {}) } }));
  const { calls, handler } = makeOnFinish();

  await processPlate({ data: plate(), onFinish: handler });

  assert.equal(calls[0].payload.assetCode, 'M-01');
  assert.equal(calls[0].payload.identifiedBy, 'ocr');
  assert.equal(inserted[0].originalKey, 'M-01/job-123/original');
});

test('processPlate keeps the operator choice over the plate reading', async () => {
  const { processPlate } = Ocr(baseDeps());
  const { calls, handler } = makeOnFinish();

  await processPlate({ data: plate({ assetCode: 'C-01' }), onFinish: handler });

  assert.equal(calls[0].payload.assetCode, 'C-01');
  assert.equal(calls[0].payload.identifiedBy, 'manual');
});

test('processPlate files unidentified plates under a neutral prefix', async () => {
  const inserted = [];
  const { processPlate } = Ocr(
    baseDeps({
      ocr: { process: ocrResult({}) },
      repository: { insertOne: async (job) => (inserted.push(job), {}) },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await processPlate({ data: plate(), onFinish: handler });

  assert.equal(calls[0].payload.assetCode, null);
  assert.equal(calls[0].payload.identifiedBy, 'none');
  assert.equal(inserted[0].originalKey, 'unidentified/job-123/original');
});

test('processPlate stores the capture location and the operator', async () => {
  const inserted = [];
  const location = { latitude: -23.5613, longitude: -46.6565, accuracy: 12 };
  const { processPlate } = Ocr(baseDeps({ repository: { insertOne: async (job) => (inserted.push(job), {}) } }));
  const { calls, handler } = makeOnFinish();

  await processPlate({ data: plate({ location, operator: 'admin' }), onFinish: handler });

  assert.deepEqual(inserted[0].location, location);
  assert.equal(calls[0].payload.operator, 'admin');
});

test('processPlate maps OCR failures to FAILED_DEPENDENCY', async () => {
  const { processPlate } = Ocr(
    baseDeps({
      ocr: {
        process: async () => {
          throw new Error('ocr-processor 503: down');
        },
      },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await processPlate({ data: plate({ assetCode: 'M-01' }), onFinish: handler });

  assert.equal(calls[0].status, 'FAILED_DEPENDENCY');
});

test('getJob returns NOT_FOUND when the job does not exist', async () => {
  const { getJob } = Ocr(baseDeps());
  const { calls, handler } = makeOnFinish();

  await getJob({ data: { id: 'missing' }, onFinish: handler });

  assert.equal(calls[0].status, 'NOT_FOUND');
});

test('getJob returns OK with signed image URLs and the capture location', async () => {
  const location = { latitude: -23.5613, longitude: -46.6565, accuracy: 12 };
  const { getJob } = Ocr(
    baseDeps({
      repository: {
        findOne: async () => ({
          _id: 'job-123',
          assetCode: 'M-01',
          identifiedBy: 'ocr',
          status: 'completed',
          fields: { asset_code: 'M-01' },
          text: 'WEG M-01',
          location,
          operator: 'admin',
          originalKey: 'M-01/job-123/original',
          processedKey: 'M-01/job-123/processed.png',
          createdAt: '2026-06-22T00:00:00.000Z',
        }),
      },
    }),
  );
  const { calls, handler } = makeOnFinish();

  await getJob({ data: { id: 'job-123' }, onFinish: handler });

  assert.equal(calls[0].status, 'OK');
  assert.equal(calls[0].payload.images.originalUrl, 'signed-original');
  assert.equal(calls[0].payload.images.processedUrl, 'signed-processed');
  assert.deepEqual(calls[0].payload.location, location);
});
