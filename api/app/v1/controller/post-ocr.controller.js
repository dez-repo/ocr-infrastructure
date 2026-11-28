'use strict';

export const PostOcr =
  ({ processPlate, responseHandler }) =>
  (req, reply) =>
    processPlate({
      data: {
        assetCode: req.body.assetCode,
        imageBase64: req.body.imageBase64,
        contentType: req.body.contentType || 'image/png',
        rotation: req.body.rotation || 0,
        location: req.body.location,
        operator: req.user?.username,
      },
      onFinish: responseHandler(req, reply),
    });
