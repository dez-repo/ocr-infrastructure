import { Routes } from './routes.js';

import { Controllers } from './controller/index.js';
import { Repository } from './repository/index.js';
import { Services } from '../services/index.js';
import { Schemas } from './schemas/index.js';
import { UseCases } from './use-cases/index.js';

export const appV1 = (dependencies) =>
  Routes({
    ...dependencies,
    Controllers,
    Repository,
    Services,
    Schemas,
    UseCases,
  });
