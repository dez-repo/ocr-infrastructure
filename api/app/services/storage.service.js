'use strict';

// Adaptador fino sobre a camada de armazenamento (@intelligent-machine/storage):
// nomeia as operações por intenção (original vs. processada) e fixa o bucket.
export const StorageService = (dependencies) => {
  const { storage } = dependencies;
  const { buckets } = storage;

  const uploadOriginal = ({ key, body, contentType }) =>
    storage.upload({ bucket: buckets.originals, key, body, contentType });

  const uploadProcessed = ({ key, body }) =>
    storage.upload({
      bucket: buckets.processed,
      key,
      body,
      contentType: 'image/png',
    });

  const signOriginal = (key) =>
    storage.getSignedURL({ bucket: buckets.originals, key });

  const signProcessed = (key) =>
    storage.getSignedURL({ bucket: buckets.processed, key });

  return {
    uploadOriginal,
    uploadProcessed,
    signOriginal,
    signProcessed,
  };
};
