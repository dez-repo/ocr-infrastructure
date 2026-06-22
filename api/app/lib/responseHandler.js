'use strict';

const getMessage = (req, statusCode, message) =>
  `[${req.method}] ${req.url} - ${statusCode} - ${message}`;

const replyHandler = (logger) => (request, reply) => ({
  onError: (statusCode, err) => {
    const message = typeof err !== 'string' ? err.message : err;
    logger.warn(getMessage(request, statusCode, message));
    reply.status(statusCode).send({ message });
  },
  onSuccess: (statusCode, message) => {
    logger.info(getMessage(request, statusCode, ''));
    reply.status(statusCode).send(message);
  },
});

// Hash map status semântico -> resposta HTTP. Despacho sem condicionais.
const responseMap = ({ onSuccess, onError }) => ({
  OK: (result) => onSuccess(200, result),
  CREATED: (result) => onSuccess(201, result),
  ACCEPTED: (result) => onSuccess(202, result),
  NOT_FOUND: (message) => onError(404, message),
  BAD_REQUEST: (message) => onError(400, message),
  UNAUTHORIZED: (message) => onError(401, message),
  CONFLICT: (message) => onError(409, message),
  FAILED_DEPENDENCY: (message) => onError(424, message),
  UNPROCESSABLE_ENTITY: (message) => onError(422, message),
  TOO_MANY_REQUESTS: (message) => onError(429, message),
  UNHANDLED_ERROR: (err) => onError(500, err),
  SERVICE_UNAVAILABLE: (err) => onError(503, err),
});

export const ResponseHandler = (logger) => {
  const handler = replyHandler(logger);
  return (request, reply) => responseMap(handler(request, reply));
};
