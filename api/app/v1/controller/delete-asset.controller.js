'use strict';

export const DeleteAsset =
  ({ deleteAsset, responseHandler }) =>
  (req, reply) =>
    deleteAsset({
      data: { code: req.params.code },
      onFinish: responseHandler(req, reply),
    });
