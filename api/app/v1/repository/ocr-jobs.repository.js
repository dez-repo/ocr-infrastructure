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
  };
};
