import { buildSensorReading, createVelocitySeries } from '../utils/random.js'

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

// Mocks the get_s1/get_s2 endpoints from the real Forzy sensor API. O Node-RED
// consulta estas rotas e grava as leituras em Motor_Forzy; o sensor só gera dados.
export default async function sensorRoutes(fastify) {
  const ranges = rangesFromConfig(fastify.config)
  const nextVelocidade = createVelocitySeries({
    min: ranges.velocidadeMin,
    max: ranges.velocidadeMax,
    step: fastify.config.SENSOR_VELOCIDADE_PASSO
  })

  fastify.get('/get_s1', async () => ({
    dados1: buildSensorReading(ranges, nextVelocidade())
  }))

  fastify.get('/get_s2', async () => ({
    dados2: buildSensorReading(ranges)
  }))
}
