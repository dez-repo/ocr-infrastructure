// Generates the randomized sensor readings returned by /get_s1 and /get_s2.

export function randomFloat(min, max, decimals = 2) {
  return Number((Math.random() * (max - min) + min).toFixed(decimals))
}

export function randomInt(min, max) {
  return Math.round(Math.random() * (max - min) + min)
}

const clamp = (value, min, max) => Math.min(max, Math.max(min, value))

// Passo pequeno a partir da leitura anterior: série contínua e de baixa variação.
export function nextVelocity(previous, { min, max, step }) {
  const delta = (Math.random() * 2 - 1) * step
  return Number(clamp(previous + delta, min, max).toFixed(3))
}

// Série de velocidade com estado próprio, iniciada no meio da faixa.
export function createVelocitySeries(options) {
  let current = (options.min + options.max) / 2
  return () => {
    current = nextVelocity(current, options)
    return current
  }
}

export function buildSensorReading(ranges, velocidade) {
  const hasVelocity = typeof velocidade === 'number'
  return {
    Velocidade: hasVelocity ? velocidade : randomFloat(ranges.velocidadeMin, ranges.velocidadeMax, 2),
    'Aceleração': randomFloat(ranges.aceleracaoMin, ranges.aceleracaoMax, 2),
    Temperatura: randomInt(ranges.temperaturaMin, ranges.temperaturaMax)
  }
}
