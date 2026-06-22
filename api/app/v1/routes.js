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

  logger.info('GET /ocr/:id');
  fastify.get('/ocr/:id', { schema: Schemas.getOcrSchema }, controller.getOcr);

  fastify.all('/', (request, reply) => {
    reply.code(200).send({ message: 'working' });
  });

  logger.info('Routes Started');
};
