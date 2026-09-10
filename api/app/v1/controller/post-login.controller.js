'use strict';

export const PostLogin =
  ({ login, responseHandler }) =>
  (req, reply) =>
    login({
      data: {
        username: req.body.username,
        password: req.body.password,
      },
      onFinish: responseHandler(req, reply),
    });
