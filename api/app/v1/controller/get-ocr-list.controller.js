'use strict';

export const GetOcrList =
  ({ listJobs, responseHandler }) =>
  (req, reply) =>
    listJobs({
      data: { assetCode: req.query.assetCode },
      onFinish: responseHandler(req, reply),
    });
