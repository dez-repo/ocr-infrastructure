'use strict';

import https from 'node:https';
import { S3Client } from '@aws-sdk/client-s3';
import { NodeHttpHandler } from '@smithy/node-http-handler';

// TLS 1.3 do Node é resetado por esta rede antes do handshake terminar; TLS 1.2 evita isso.
// keepAlive desligado: a rede derruba sockets aleatoriamente e reaproveitar um
// socket morto faz os retries baterem sempre na mesma conexão quebrada.
const httpsAgent = new https.Agent({ maxVersion: 'TLSv1.2', keepAlive: false });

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
    // A rede derruba conex\u00f5es aleatoriamente (socket hang up); o retry real
    // acontece na camada de storage.js, aqui deixamos o padr\u00e3o do SDK.
    requestHandler: new NodeHttpHandler({ httpsAgent, connectionTimeout: 5000, requestTimeout: 8000 }),
  });
