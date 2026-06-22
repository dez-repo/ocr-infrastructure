'use strict';

import { S3Client } from '@aws-sdk/client-s3';

// Cria o cliente S3 apontado para o endpoint R2 da conta. O endpoint deriva
// exclusivamente do account id; região é sempre "auto" no R2.
export const createR2Client = ({ accountId, accessKeyId, secretAccessKey }) =>
  new S3Client({
    region: 'auto',
    endpoint: `https://${accountId}.r2.cloudflarestorage.com`,
    credentials: {
      accessKeyId,
      secretAccessKey,
    },
  });
