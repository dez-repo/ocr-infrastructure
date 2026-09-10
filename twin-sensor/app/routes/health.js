export default async function healthRoutes(fastify) {
  fastify.get('/', async () => ({
    service: 'mock-forzy-api',
    endpoints: ['/get_s1', '/get_s2']
  }))

  fastify.get('/v1', async () => ({ status: 'ok' }))
}
