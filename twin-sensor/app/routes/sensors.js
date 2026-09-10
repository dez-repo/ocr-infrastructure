import { buildSensorReading } from '../utils/random.js'

function rangesFromConfig(config) {
  return {
    velocidadeMin: config.SENSOR_VELOCIDADE_MIN,
    velocidadeMax: config.SENSOR_VELOCIDADE_MAX,
    aceleracaoMin: config.SENSOR_ACELERACAO_MIN,
    aceleracaoMax: config.SENSOR_ACELERACAO_MAX,
    temperaturaMin: config.SENSOR_TEMPERATURA_MIN,
    temperaturaMax: config.SENSOR_TEMPERATURA_MAX
  }
}

// Mocks the get_s1/get_s2 endpoints from the real Forzy sensor API with randomized readings.
export default async function sensorRoutes(fastify) {
  const ranges = rangesFromConfig(fastify.config)

  fastify.get('/get_s1', async () => ({
    dados1: buildSensorReading(ranges)
  }))

  fastify.get('/get_s2', async () => ({
    dados2: buildSensorReading(ranges)
  }))
}
