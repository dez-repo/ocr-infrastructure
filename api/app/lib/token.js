'use strict';

// Token de login assinado com HMAC-SHA256, no formato JWT (HS256). Sem
// dependências: as primitivas de cripto chegam injetadas, como no Cryptograph
// do template fflagz-auth, o que mantém as funções puras e testáveis.
const base64url = (value) => Buffer.from(value).toString('base64url');

const HEADER = base64url(JSON.stringify({ alg: 'HS256', typ: 'JWT' }));

export const Token = ({ createHmac, timingSafeEqual, secret, ttlSeconds, now = () => Date.now() }) => {
  const signature = (content) => createHmac('sha256', secret).update(content).digest('base64url');

  // Comparação em tempo constante; o HMAC iguala os tamanhos antes do confronto.
  const matches = (provided, expected) => {
    const left = Buffer.from(signature(String(provided ?? '')));
    const right = Buffer.from(signature(String(expected ?? '')));
    return timingSafeEqual(left, right);
  };

  const decode = (payload) => {
    try {
      return JSON.parse(Buffer.from(payload, 'base64url').toString('utf8'));
    } catch {
      return null;
    }
  };

  const sign = (claims) => {
    const issuedAt = Math.floor(now() / 1000);
    const payload = base64url(JSON.stringify({ ...claims, iat: issuedAt, exp: issuedAt + ttlSeconds }));
    const content = `${HEADER}.${payload}`;
    return `${content}.${signature(content)}`;
  };

  // Devolve as claims de um token íntegro e dentro da validade; `null` em qualquer outro caso.
  const verify = (token) => {
    const parts = String(token ?? '').split('.');
    const isWellFormed = parts.length === 3;
    if (!isWellFormed) return null;

    const [header, payload, sig] = parts;
    const expected = Buffer.from(signature(`${header}.${payload}`));
    const received = Buffer.from(sig);
    const isAuthentic = expected.length === received.length && timingSafeEqual(expected, received);
    if (!isAuthentic) return null;

    const claims = decode(payload);
    const isExpired = !claims || claims.exp * 1000 <= now();
    if (isExpired) return null;

    return claims;
  };

  return { sign, verify, matches };
};
