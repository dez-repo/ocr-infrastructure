'use strict';

export const GetAsset =
  ({ getAsset, responseHandler }) =>
  (req, reply) =>
    getAsset({
      data: { code: req.params.code },
      onFinish: responseHandler(req, reply),
    });
