export const getOcrListSchema = {
  querystring: {
    type: 'object',
    properties: {
      assetCode: { type: 'string' },
    },
  },
};
