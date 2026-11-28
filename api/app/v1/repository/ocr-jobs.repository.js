'use strict';

export const OcrJobs = (dependencies) => {
  const {
    collections: { ocrJobs },
    db,
    logger,
  } = dependencies;

  logger.info(`Start Collection - ${ocrJobs}`);

  const _jobs = db.collection(ocrJobs);

  return {
    insertOne: (job) => _jobs.insertOne(job),
    findOne: (query) => _jobs.findOne(query),
    find: async (query = {}) => {
      const cursor = await _jobs.find(query);
      return cursor.sort({ createdAt: -1 }).toArray();
    },
  };
};
