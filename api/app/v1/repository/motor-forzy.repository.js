'use strict';

// Coleção gravada pelo fluxo Node-RED real do gêmeo digital Forzy (não simulada).
export const MotorForzy = (dependencies) => {
  const {
    collections: { motorForzy, motorForzyDatabase },
    db,
    logger,
  } = dependencies;

  logger.info(`Start Collection - ${motorForzyDatabase}.${motorForzy}`);

  // O SimpleConnection toma "<db>?authSource=admin" inteiro como nome do banco;
  // o Node-RED grava no banco pelo nome real, então abrimos esse banco explicitamente.
  const _readings = db.client.db(motorForzyDatabase).collection(motorForzy);

  return {
    findLatestBySensor: async (sensor) => {
      const cursor = await _readings.find({ sensor });
      const [latest] = await cursor.sort({ timestamp: -1 }).limit(1).toArray();
      return latest ?? null;
    },
  };
};
