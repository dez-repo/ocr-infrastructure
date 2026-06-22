export const DBStartup = async (deps) => {
  const {
    env: {
      db: { databaseURL },
    },
    logger,
    SimpleConnection,
  } = deps;

  try {
    logger.info(`DATABASE URL: ${databaseURL}`);

    const db = new SimpleConnection(databaseURL);
    await db.open();

    return { db };
  } catch (err) {
    logger.error(`STARTUP ERROR: ${err}`);
    throw err;
  }
};
