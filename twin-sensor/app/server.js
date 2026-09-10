import Fastify from 'fastify'
import fastifyEnv from '@fastify/env'
import fastifyCors from '@fastify/cors'
import fastifyHelmet from '@fastify/helmet'
import fastifyEtag from '@fastify/etag'
import { envSchema } from './env-schema.js'
import healthRoutes from './routes/health.js'
import sensorRoutes from './routes/sensors.js'

// Builds a fully configured Fastify instance without starting the HTTP listener, so tests can use `.inject()`.
export async function buildServer() {
  const logPath = process.env.LOG_PATH

  const fastify = Fastify({
    logger: {
      level: process.env.LOG_LEVEL || 'info',
      ...(logPath ? { transport: { target: 'pino/file', options: { destination: logPath } } } : {})
    }
  })

  await fastify.register(fastifyEnv, { schema: envSchema })
  await fastify.register(fastifyCors)
  await fastify.register(fastifyHelmet)
  await fastify.register(fastifyEtag)
  await fastify.register(healthRoutes)
  await fastify.register(sensorRoutes)

  return fastify
}
