'use strict';

export const Assets = (dependencies) => {
  const {
    collections: { assets },
    db,
    logger,
  } = dependencies;

  logger.info(`Start Collection - ${assets}`);

  const _assets = db.collection(assets);

  return {
    insertOne: (asset) => _assets.insertOne(asset),
    findOne: (query) => _assets.findOne(query),
    find: async (query = {}) => {
      const cursor = await _assets.find(query);
      return cursor.sort({ code: 1 }).toArray();
    },
    updateOne: (query, data) => _assets.updateOne(query, { $set: data }),
    deleteOne: (query) => _assets.deleteOne(query),
  };
};
