'use strict';

import {
  PutObjectCommand,
  GetObjectCommand,
  DeleteObjectCommand,
} from '@aws-sdk/client-s3';
import { getSignedUrl } from '@aws-sdk/s3-request-presigner';

// Normaliza o corpo do objeto: aceita Buffer pronto ou string base64.
const toBuffer = (body) => {
  const isBuffer = Buffer.isBuffer(body);
  if (isBuffer) return body;
  return Buffer.from(body, 'base64');
};

// Fábrica da camada de armazenamento. As dependências de SDK são injetáveis
// para manter as funções puras e testáveis; os padrões reais ficam aqui.
export const R2Storage = (deps) => {
  const {
    client,
    buckets,
    commands = { PutObjectCommand, GetObjectCommand, DeleteObjectCommand },
    sign = getSignedUrl,
  } = deps;

  const { PutObjectCommand: Put, GetObjectCommand: Get, DeleteObjectCommand: Del } =
    commands;

  const upload = ({ bucket, key, body, contentType }) =>
    client.send(
      new Put({
        Bucket: bucket,
        Key: key,
        Body: toBuffer(body),
        ContentType: contentType,
      }),
    );

  const getSignedURL = ({ bucket, key, expiresIn = 3600 }) =>
    sign(client, new Get({ Bucket: bucket, Key: key }), { expiresIn });

  const remove = ({ bucket, key }) =>
    client.send(new Del({ Bucket: bucket, Key: key }));

  return {
    buckets,
    upload,
    getSignedURL,
    remove,
  };
};
