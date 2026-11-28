import { createHmac, randomUUID, timingSafeEqual } from 'node:crypto';
import fs from 'node:fs';

import Fastify from 'fastify';
import cors from '@fastify/cors';
import pino from 'pino';

import { ObjectId } from 'mongodb';
import { SimpleConnection } from 'simple-connection/dist/index.js';

import { appV1 } from './v1/index.js';
import { StartupConfig } from './config/index.js';

fs.mkdirSync('./logs', { recursive: true });

const streams = [
  { stream: process.stdout },
  { stream: fs.createWriteStream('./logs/intelligent-machine.logs') },
];

const logger = pino({}, pino.multistream(streams));

logger.info('Starting Intelligent Machine API');
const fastify = Fastify({ logger });

StartupConfig({
  logger,
  fastify,
  SimpleConnection,
  createHmac,
  timingSafeEqual,
}).then(async (startupConfig) => {
  fastify.log.info('fastify started');

  const dependencies = {
    ObjectId,
    randomUUID,
    ...startupConfig,
  };

  await fastify.register(cors);

  fastify.register(
    (app, _, done) => {
      appV1({
        ...dependencies,
        fastify: app,
      });
      done();
    },
    { prefix: '/v1' },
  );

  try {
    fastify.listen({
      host: '0.0.0.0',
      port: startupConfig.env.app.port,
    });
  } catch (err) {
    fastify.log.error(err);
    process.exit(1);
  }
});
