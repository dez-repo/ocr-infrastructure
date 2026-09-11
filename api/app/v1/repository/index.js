'use strict';

import { OcrJobs } from './ocr-jobs.repository.js';
import { Assets } from './assets.repository.js';
import { MotorForzy } from './motor-forzy.repository.js';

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
    assets: Assets({ db, collections, logger }),
    motorForzy: MotorForzy({ db, collections, logger }),
  };
};
