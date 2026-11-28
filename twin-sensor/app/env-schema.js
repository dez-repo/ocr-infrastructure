// JSON schema consumed by @fastify/env to validate and default the runtime configuration.
export const envSchema = {
  type: 'object',
  properties: {
    NODE_ENV: { type: 'string', default: 'development' },
    HOST: { type: 'string', default: '0.0.0.0' },
    PORT: { type: 'number', default: 3001 },
    LOG_LEVEL: { type: 'string', default: 'info' },
    LOG_PATH: { type: 'string', default: '' },
    SENSOR_VELOCIDADE_MIN: { type: 'number', default: 0 },
    SENSOR_VELOCIDADE_MAX: { type: 'number', default: 0.2 },
    SENSOR_VELOCIDADE_PASSO: { type: 'number', default: 0.005 },
    SENSOR_ACELERACAO_MIN: { type: 'number', default: -0.05 },
    SENSOR_ACELERACAO_MAX: { type: 'number', default: 0.05 },
    SENSOR_TEMPERATURA_MIN: { type: 'number', default: 20 },
    SENSOR_TEMPERATURA_MAX: { type: 'number', default: 45 }
  }
}
