import 'dotenv/config'
import { buildServer } from './server.js'

const fastify = await buildServer()

try {
  await fastify.listen({ host: fastify.config.HOST, port: fastify.config.PORT })
} catch (err) {
  fastify.log.error(err)
  process.exit(1)
}
