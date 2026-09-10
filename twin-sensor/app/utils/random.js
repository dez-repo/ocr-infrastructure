// Generates the randomized sensor readings returned by /get_s1 and /get_s2.

export function randomFloat(min, max, decimals = 2) {
  return Number((Math.random() * (max - min) + min).toFixed(decimals))
}

export function randomInt(min, max) {
  return Math.round(Math.random() * (max - min) + min)
}

export function buildSensorReading(ranges) {
  return {
    Velocidade: randomFloat(ranges.velocidadeMin, ranges.velocidadeMax, 2),
    'Aceleração': randomFloat(ranges.aceleracaoMin, ranges.aceleracaoMax, 2),
    Temperatura: randomInt(ranges.temperaturaMin, ranges.temperaturaMax)
  }
}
