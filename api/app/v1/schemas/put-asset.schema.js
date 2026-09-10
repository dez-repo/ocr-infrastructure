export const putAssetSchema = {
  params: {
    type: 'object',
    properties: {
      code: { type: 'string', minLength: 1 },
    },
    required: ['code'],
  },
  body: {
    type: 'object',
    properties: {
      type: { type: 'string', minLength: 1 },
      sector: { type: 'string' },
      manufacturer: { type: 'string' },
      model: { type: 'string' },
      expectedPlateFields: {
        type: 'array',
        items: { type: 'string' },
      },
      digitalTwin: { type: 'boolean' },
    },
    required: ['type'],
  },
};
