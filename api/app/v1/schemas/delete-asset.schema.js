export const deleteAssetSchema = {
  params: {
    type: 'object',
    properties: {
      code: { type: 'string', minLength: 1 },
    },
    required: ['code'],
  },
};
