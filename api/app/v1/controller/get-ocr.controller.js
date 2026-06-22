'use strict';

export const GetOcr =
  ({ getJob, responseHandler }) =>
  (req, reply) =>
    getJob({
      data: { id: req.params.id },
      onFinish: responseHandler(req, reply),
    });
