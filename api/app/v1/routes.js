export const Routes = (deps) => {
  const {
    db,
    env,
    fastify,
    logger,
    storage,
    Controllers,
    Repository,
    Services,
    Schemas,
    UseCases,
    ...dependencies
  } = deps;

  const repositories = Repository({ db, env, logger });

  const services = Services({ env, storage, logger });

  const controller = Controllers({
    ...dependencies,
    ...UseCases({
      ...dependencies,
      env,
      logger,
      repositories,
      services,
    }),
    logger,
  });

  logger.info('Start Routes');

  logger.info('POST /ocr');
  fastify.post('/ocr', { schema: Schemas.postOcrSchema }, controller.postOcr);

  logger.info('GET /ocr');
  fastify.get('/ocr', { schema: Schemas.getOcrListSchema }, controller.getOcrList);

  logger.info('GET /ocr/:id');
  fastify.get('/ocr/:id', { schema: Schemas.getOcrSchema }, controller.getOcr);

  logger.info('POST /assets');
  fastify.post('/assets', { schema: Schemas.postAssetSchema }, controller.postAsset);

  logger.info('GET /assets');
  fastify.get('/assets', controller.getAssets);

  logger.info('GET /assets/:code');
  fastify.get('/assets/:code', { schema: Schemas.getAssetSchema }, controller.getAsset);

  logger.info('PUT /assets/:code');
  fastify.put('/assets/:code', { schema: Schemas.putAssetSchema }, controller.putAsset);

  logger.info('DELETE /assets/:code');
  fastify.delete('/assets/:code', { schema: Schemas.deleteAssetSchema }, controller.deleteAsset);

  fastify.all('/', (request, reply) => {
    reply.code(200).send({ message: 'working' });
  });

  logger.info('Routes Started');
};
