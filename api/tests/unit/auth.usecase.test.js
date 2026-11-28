'use strict';

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHmac, timingSafeEqual } from 'node:crypto';

import { Auth } from '../../app/v1/use-cases/auth.js';
import { Token } from '../../app/lib/token.js';

const noopLogger = { trace() {}, warn() {}, error() {} };

const token = Token({ createHmac, timingSafeEqual, secret: 'test-secret', ttlSeconds: 60 });

const makeOnFinish = () => {
  const calls = [];
  const record = (status) => (payload) => calls.push({ status, payload });
  return {
    calls,
    handler: {
      OK: record('OK'),
      UNAUTHORIZED: record('UNAUTHORIZED'),
      SERVICE_UNAVAILABLE: record('SERVICE_UNAVAILABLE'),
    },
  };
};

const makeAuth = (credentials = {}) =>
  Auth({
    logger: noopLogger,
    token,
    env: { auth: { username: 'admin', password: 'forzy', tokenTtlSeconds: 60, ...credentials } },
  });

test('login returns a signed token for valid credentials', async () => {
  const { login } = makeAuth();
  const { calls, handler } = makeOnFinish();

  await login({ data: { username: 'admin', password: 'forzy' }, onFinish: handler });

  assert.equal(calls[0].status, 'OK');
  assert.equal(token.verify(calls[0].payload.token).sub, 'admin');
  assert.deepEqual(calls[0].payload.user, { username: 'admin' });
});

test('login refuses wrong credentials', async () => {
  const { login } = makeAuth();
  const { calls, handler } = makeOnFinish();

  await login({ data: { username: 'admin', password: 'wrong' }, onFinish: handler });

  assert.equal(calls[0].status, 'UNAUTHORIZED');
});

test('login is unavailable when credentials are not configured', async () => {
  const { login } = makeAuth({ username: '', password: '' });
  const { calls, handler } = makeOnFinish();

  await login({ data: { username: 'admin', password: 'forzy' }, onFinish: handler });

  assert.equal(calls[0].status, 'SERVICE_UNAVAILABLE');
});
