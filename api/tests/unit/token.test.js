'use strict';

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHmac, timingSafeEqual } from 'node:crypto';

import { Token } from '../../app/lib/token.js';
import { AuthGuard } from '../../app/lib/auth-guard.js';

const NOON = Date.parse('2026-09-10T12:00:00Z');

const makeToken = (now = () => NOON) =>
  Token({ createHmac, timingSafeEqual, secret: 'test-secret', ttlSeconds: 60, now });

test('sign produces a token that verify accepts', () => {
  const token = makeToken();
  const claims = token.verify(token.sign({ sub: 'admin' }));

  assert.equal(claims.sub, 'admin');
});

test('verify rejects a tampered payload', () => {
  const token = makeToken();
  const [header, , signature] = token.sign({ sub: 'admin' }).split('.');
  const forged = Buffer.from(JSON.stringify({ sub: 'root', exp: 9999999999 })).toString('base64url');

  assert.equal(token.verify(`${header}.${forged}.${signature}`), null);
});

test('verify rejects an expired token', () => {
  const issued = makeToken(() => NOON).sign({ sub: 'admin' });
  const later = makeToken(() => NOON + 61 * 1000);

  assert.equal(later.verify(issued), null);
});

test('verify rejects malformed input', () => {
  const token = makeToken();

  assert.equal(token.verify(undefined), null);
  assert.equal(token.verify('not-a-token'), null);
});

test('matches compares secrets regardless of length', () => {
  const token = makeToken();

  assert.equal(token.matches('forzy', 'forzy'), true);
  assert.equal(token.matches('forz', 'forzy'), false);
  assert.equal(token.matches(undefined, 'forzy'), false);
});

const fakeReply = () => {
  const sent = {};
  const reply = {
    code: (status) => {
      sent.status = status;
      return reply;
    },
    send: (body) => {
      sent.body = body;
      return reply;
    },
  };
  return { reply, sent };
};

test('AuthGuard rejects requests without a bearer token', async () => {
  const guard = AuthGuard({ token: makeToken() });
  const { reply, sent } = fakeReply();

  await guard({ headers: {} }, reply);

  assert.equal(sent.status, 401);
});

test('AuthGuard exposes the authenticated user', async () => {
  const token = makeToken();
  const guard = AuthGuard({ token });
  const request = { headers: { authorization: `Bearer ${token.sign({ sub: 'admin' })}` } };
  const { reply, sent } = fakeReply();

  await guard(request, reply);

  assert.equal(sent.status, undefined);
  assert.deepEqual(request.user, { username: 'admin' });
});
