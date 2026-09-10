'use strict';

export const PutAsset =
  ({ updateAsset, responseHandler }) =>
  (req, reply) =>
    updateAsset({
      data: {
        code: req.params.code,
        type: req.body.type,
        sector: req.body.sector,
        manufacturer: req.body.manufacturer,
        model: req.body.model,
        expectedPlateFields: req.body.expectedPlateFields,
        digitalTwin: req.body.digitalTwin,
      },
      onFinish: responseHandler(req, reply),
    });
