'use strict';

export const GetAssetTelemetry =
  ({ getAssetTelemetry, responseHandler }) =>
  (req, reply) =>
    getAssetTelemetry({
      data: { code: req.params.code },
      onFinish: responseHandler(req, reply),
    });
