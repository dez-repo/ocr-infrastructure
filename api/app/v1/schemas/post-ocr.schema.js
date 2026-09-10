export const postOcrSchema = {
  body: {
    type: 'object',
    properties: {
      // Opcional: sem código, o ativo é identificado pela placa (campo asset_code do OCR).
      assetCode: { type: 'string', minLength: 1 },
      imageBase64: { type: 'string', minLength: 1 },
      contentType: { type: 'string' },
      rotation: { type: 'number' },
      // Geolocalização do aparelho no momento da foto.
      location: {
        type: 'object',
        properties: {
          latitude: { type: 'number', minimum: -90, maximum: 90 },
          longitude: { type: 'number', minimum: -180, maximum: 180 },
          accuracy: { type: 'number', minimum: 0 },
          capturedAt: { type: 'string' },
        },
        required: ['latitude', 'longitude'],
      },
    },
    required: ['imageBase64'],
  },
};
