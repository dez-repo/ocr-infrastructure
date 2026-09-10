'use strict';

export const GetAssets =
  ({ listAssets, responseHandler }) =>
  (req, reply) =>
    listAssets({
      onFinish: responseHandler(req, reply),
    });
