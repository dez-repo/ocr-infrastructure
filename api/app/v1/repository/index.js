'use strict';

import { OcrJobs } from './ocr-jobs.repository.js';

export const Repository = (deps) => {
  const {
    db,
    env: {
      db: { collections },
    },
    logger,
  } = deps;

  return {
    ocrJobs: OcrJobs({ db, collections, logger }),
  };
};
