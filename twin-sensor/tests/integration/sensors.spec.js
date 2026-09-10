import { expect } from 'chai'
import { buildServer } from '../../app/server.js'

describe('sensor endpoints', () => {
  let app

  beforeEach(async () => {
    app = await buildServer()
  })

  afterEach(async () => {
    await app.close()
  })

  it('GET /get_s1 returns dados1 with randomized readings', async () => {
    const response = await app.inject({ method: 'GET', url: '/get_s1' })

    expect(response.statusCode).to.equal(200)
    expect(response.json()).to.have.all.keys('dados1')
  })

  it('GET /get_s2 returns dados2 with randomized readings', async () => {
    const response = await app.inject({ method: 'GET', url: '/get_s2' })

    expect(response.statusCode).to.equal(200)
    expect(response.json()).to.have.all.keys('dados2')
  })

  it('GET /v1 responds ok for the container healthcheck', async () => {
    const response = await app.inject({ method: 'GET', url: '/v1' })

    expect(response.statusCode).to.equal(200)
    expect(response.json()).to.deep.equal({ status: 'ok' })
  })
})
