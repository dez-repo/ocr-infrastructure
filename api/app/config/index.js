import { createStorage } from '@intelligent-machine/storage';

import { DBStartup } from './db.config.js';
import envConfig from './env.config.js';
import { ResponseHandler } from '../lib/index.js';

export const StartupConfig = async ({ logger, fastify, SimpleConnection }) => {
  logger.info('Starting startup config');

  const config = { env: envConfig };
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
    logger: fastify.log,
    responseHandler,
  };
};
