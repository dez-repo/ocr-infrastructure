'use strict';

const BEARER = /^Bearer\s+(.+)$/i;

// Hook `onRequest` das rotas protegidas: exige `Authorization: Bearer <token>`
// emitido por POST /v1/auth/login e expõe o usuário em `request.user`.
export const AuthGuard = ({ token }) => async (request, reply) => {
  const [, credential] = String(request.headers.authorization ?? '').match(BEARER) ?? [];
  const claims = token.verify(credential);

  const isAuthenticated = Boolean(claims);
  if (!isAuthenticated) {
    return reply.code(401).send({ message: 'Authentication required' });
  }

  request.user = { username: claims.sub };
};
