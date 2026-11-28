'use strict';

export const PostAsset =
  ({ createAsset, responseHandler }) =>
  (req, reply) =>
    createAsset({
      data: {
        code: req.body.code,
        type: req.body.type,
        sector: req.body.sector,
        manufacturer: req.body.manufacturer,
        model: req.body.model,
        expectedPlateFields: req.body.expectedPlateFields,
        digitalTwin: req.body.digitalTwin,
      },
      onFinish: responseHandler(req, reply),
    });
