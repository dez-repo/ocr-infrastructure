import { createStorage } from '@intelligent-machine/storage';

import { DBStartup } from './db.config.js';
import envConfig from './env.config.js';
import { ResponseHandler, Token } from '../lib/index.js';

export const StartupConfig = async ({ logger, fastify, SimpleConnection, createHmac, timingSafeEqual }) => {
  logger.info('Starting startup config');

  const config = { env: envConfig };

  // Sem segredo não há como assinar tokens: falha no arranque, não no primeiro login.
  const hasSecret = Boolean(config.env.app.secret);
  if (!hasSecret) {
    throw new Error('APP_SECRET is required to sign login tokens');
  }

  const responseHandler = ResponseHandler(fastify.log);

  const dBStartup = await DBStartup({
    logger,
    SimpleConnection,
    ...config,
  });

  return {
    ...config,
    ...dBStartup,
    storage: createStorage(),
    token: Token({
      createHmac,
      timingSafeEqual,
      secret: config.env.app.secret,
      ttlSeconds: config.env.auth.tokenTtlSeconds,
    }),
    logger: fastify.log,
    responseHandler,
  };
};
