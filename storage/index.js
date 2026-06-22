'use strict';

import { StorageConfig } from './src/config.js';
import { createR2Client } from './src/client.js';
import { R2Storage } from './src/storage.js';

export { StorageConfig, createR2Client, R2Storage };

// Montagem padrão: lê a configuração do ambiente, cria o cliente R2 e
// devolve a camada de armazenamento pronta para uso.
export const createStorage = (env = process.env) => {
  const config = StorageConfig(env);
  const client = createR2Client(config);
  return R2Storage({ client, buckets: config.buckets });
};
