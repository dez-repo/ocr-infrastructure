import { AuthGuard } from '../lib/index.js';
import { SeedDemoData } from './seed.js';

export const Routes = (deps) => {
  const {
    db,
    env,
    fastify,
    logger,
    storage,
    token,
    Controllers,
    Repository,
    Services,
    Schemas,
    UseCases,
    ...dependencies
  } = deps;

  const repositories = Repository({ db, env, logger });

  const shouldSeedDemo = env.seed.demoData;
  if (shouldSeedDemo) {
    SeedDemoData({ repositories, logger })().catch((err) => logger.error(err.stack));
  }

  const services = Services({ env, storage, logger });

  const controller = Controllers({
    ...dependencies,
    ...UseCases({
      ...dependencies,
      env,
      logger,
      repositories,
      services,
      token,
    }),
    logger,
  });

  // Rotas protegidas exigem `Authorization: Bearer <token>` emitido por POST /auth/login.
  const authenticated = { onRequest: AuthGuard({ token }) };
  fastify.decorateRequest('user', null);

  logger.info('Start Routes');

  logger.info('POST /auth/login');
  fastify.post('/auth/login', { schema: Schemas.postLoginSchema }, controller.postLogin);

  logger.info('POST /ocr');
  fastify.post('/ocr', { ...authenticated, schema: Schemas.postOcrSchema }, controller.postOcr);

  logger.info('GET /ocr');
  fastify.get('/ocr', { ...authenticated, schema: Schemas.getOcrListSchema }, controller.getOcrList);

  logger.info('GET /ocr/:id');
  fastify.get('/ocr/:id', { ...authenticated, schema: Schemas.getOcrSchema }, controller.getOcr);

  logger.info('POST /assets');
  fastify.post('/assets', { ...authenticated, schema: Schemas.postAssetSchema }, controller.postAsset);

  logger.info('GET /assets');
  fastify.get('/assets', { ...authenticated }, controller.getAssets);

  logger.info('GET /assets/:code');
  fastify.get('/assets/:code', { ...authenticated, schema: Schemas.getAssetSchema }, controller.getAsset);

  logger.info('GET /assets/:code/telemetry');
  fastify.get(
    '/assets/:code/telemetry',
    { ...authenticated, schema: Schemas.getAssetSchema },
    controller.getAssetTelemetry,
  );

  logger.info('PUT /assets/:code');
  fastify.put('/assets/:code', { ...authenticated, schema: Schemas.putAssetSchema }, controller.putAsset);

  logger.info('DELETE /assets/:code');
  fastify.delete('/assets/:code', { ...authenticated, schema: Schemas.deleteAssetSchema }, controller.deleteAsset);

  fastify.all('/', (request, reply) => {
    reply.code(200).send({ message: 'working' });
  });

  logger.info('Routes Started');
};
