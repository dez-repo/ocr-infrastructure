export const postAssetSchema = {
  body: {
    type: 'object',
    properties: {
      code: { type: 'string', minLength: 1 },
      type: { type: 'string', minLength: 1 },
      sector: { type: 'string' },
      manufacturer: { type: 'string' },
      model: { type: 'string' },
      expectedPlateFields: {
        type: 'array',
        items: { type: 'string' },
      },
    },
    required: ['code', 'type'],
  },
};
