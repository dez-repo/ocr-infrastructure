'use strict';

// Configuração própria do armazenamento. Reaproveita apenas os ACESSOS ao
// R2 (account id + chaves); os buckets são exclusivos deste projeto e nunca
// reutilizam a configuração de outro serviço.
export const StorageConfig = (env = process.env) =>
  Object.freeze({
    accountId: env.R2_ACCOUNT_ID,
    accessKeyId: env.R2_ACCESS_KEY_ID,
    secretAccessKey: env.R2_SECRET_ACCESS_KEY,
    buckets: Object.freeze({
      originals: env.R2_ORIGINALS_BUCKET,
      processed: env.R2_PROCESSED_BUCKET,
    }),
  });
