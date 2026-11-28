// Garante que o ativo simulado (gêmeo digital Forzy) exista para a demonstração.
// Idempotente: nunca sobrescreve um ativo já cadastrado.
const DEMO_ASSET = {
  _id: 'M-01',
  type: 'Motor elétrico',
  sector: 'Linha de Produção 1',
  manufacturer: 'WEG',
  model: 'W22',
  expectedPlateFields: ['potência', 'tensão', 'corrente', 'nº série'],
  digitalTwin: true,
};

export const SeedDemoData =
  ({ repositories: { assets }, logger }) =>
  async () => {
    const existing = await assets.findOne({ _id: DEMO_ASSET._id });

    const alreadyRegistered = Boolean(existing);
    if (alreadyRegistered) return;

    const now = new Date().toISOString();
    await assets.insertOne({ ...DEMO_ASSET, createdAt: now, updatedAt: now });
    logger.info(`Seeded demo asset ${DEMO_ASSET._id} (digital twin)`);
  };
