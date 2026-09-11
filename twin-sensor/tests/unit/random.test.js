import { expect } from 'chai'
import { randomFloat, randomInt, buildSensorReading, createVelocitySeries } from '../../app/utils/random.js'

describe('random utils', () => {
  it('keeps randomFloat within range and decimal precision', () => {
    for (let i = 0; i < 50; i += 1) {
      const value = randomFloat(0, 1, 2)
      expect(value).to.be.at.least(0)
      expect(value).to.be.at.most(1)
      expect(value).to.equal(Number(value.toFixed(2)))
    }
  })

  it('keeps randomInt within an inclusive integer range', () => {
    for (let i = 0; i < 50; i += 1) {
      const value = randomInt(20, 45)
      expect(value).to.be.at.least(20)
      expect(value).to.be.at.most(45)
      expect(Number.isInteger(value)).to.equal(true)
    }
  })

  it('keeps the velocity series in range with small steps', () => {
    const options = { min: 0.3, max: 0.4, step: 0.005 }
    const next = createVelocitySeries(options)
    let previous = (options.min + options.max) / 2
    for (let i = 0; i < 200; i += 1) {
      const value = next()
      expect(value).to.be.within(options.min, options.max)
      expect(Math.abs(value - previous)).to.be.at.most(options.step + 0.001)
      previous = value
    }
  })

  it('builds a sensor reading with the expected keys', () => {
    const reading = buildSensorReading({
      velocidadeMin: 0,
      velocidadeMax: 0.2,
      aceleracaoMin: -0.05,
      aceleracaoMax: 0.05,
      temperaturaMin: 20,
      temperaturaMax: 45
    })

    expect(reading).to.have.all.keys('Velocidade', 'Aceleração', 'Temperatura')
  })
})
