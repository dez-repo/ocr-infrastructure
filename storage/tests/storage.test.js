'use strict';

import { test } from 'node:test';
import assert from 'node:assert/strict';

import { R2Storage } from '../src/storage.js';

// Comandos falsos: guardam apenas a entrada recebida para inspeção.
const fakeCommands = {
  PutObjectCommand: class {
    constructor(input) {
      this.input = input;
    }
  },
  GetObjectCommand: class {
    constructor(input) {
      this.input = input;
    }
  },
  DeleteObjectCommand: class {
    constructor(input) {
      this.input = input;
    }
  },
};

const makeStorage = () => {
  const sent = [];
  const signed = [];
  const client = { send: (cmd) => (sent.push(cmd), Promise.resolve('ok')) };
  const sign = (_client, cmd, opts) => (
    signed.push({ cmd, opts }), Promise.resolve('signed-url')
  );
  const storage = R2Storage({
    client,
    buckets: { originals: 'o', processed: 'p' },
    commands: fakeCommands,
    sign,
  });
  return { storage, sent, signed };
};

test('upload decodes base64 body into a Buffer', async () => {
  const { storage, sent } = makeStorage();
  await storage.upload({
    bucket: 'o',
    key: 'M-01.png',
    body: Buffer.from('hello').toString('base64'),
    contentType: 'image/png',
  });

  const [command] = sent;
  assert.equal(command.input.Bucket, 'o');
  assert.equal(command.input.Key, 'M-01.png');
  assert.ok(Buffer.isBuffer(command.input.Body));
  assert.equal(command.input.Body.toString(), 'hello');
});

test('upload keeps an existing Buffer untouched', async () => {
  const { storage, sent } = makeStorage();
  const buf = Buffer.from([1, 2, 3]);
  await storage.upload({ bucket: 'p', key: 'k', body: buf });

  assert.equal(sent[0].input.Body, buf);
});

test('getSignedURL forwards the expiry to the signer', async () => {
  const { storage, signed } = makeStorage();
  const url = await storage.getSignedURL({ bucket: 'o', key: 'k', expiresIn: 60 });

  assert.equal(url, 'signed-url');
  assert.equal(signed[0].opts.expiresIn, 60);
});

test('remove targets the right bucket and key', async () => {
  const { storage, sent } = makeStorage();
  await storage.remove({ bucket: 'p', key: 'gone.png' });

  assert.equal(sent[0].input.Bucket, 'p');
  assert.equal(sent[0].input.Key, 'gone.png');
});
