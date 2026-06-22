export const postOcrSchema = {
  body: {
    type: 'object',
    properties: {
      assetCode: { type: 'string', minLength: 1 },
      imageBase64: { type: 'string', minLength: 1 },
      contentType: { type: 'string' },
      rotation: { type: 'number' },
    },
    required: ['assetCode', 'imageBase64'],
  },
};
