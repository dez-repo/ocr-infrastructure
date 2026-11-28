'use strict';

// Sessão do front-end: guarda o token emitido por POST /v1/auth/login e protege
// as páginas. A validade é conferida aqui só para a experiência de uso — quem
// decide de verdade é a API, que recusa tokens inválidos com 401.
const Auth = (() => {
  const TOKEN_KEY = 'im.token';
  // Só redireciona para páginas locais após o login (evita open redirect).
  const SAFE_NEXT = /^[a-z-]+\.html(\?[\w=&%.-]*)?$/;

  const storage = {
    read: () => {
      try {
        return localStorage.getItem(TOKEN_KEY);
      } catch {
        return null;
      }
    },
    write: (value) => {
      try {
        localStorage.setItem(TOKEN_KEY, value);
      } catch {
        // navegador sem storage: a sessão dura só esta página
      }
    },
    remove: () => {
      try {
        localStorage.removeItem(TOKEN_KEY);
      } catch {
        // nada a limpar
      }
    },
  };

  const decodeClaims = (token) => {
    try {
      const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
      return JSON.parse(atob(payload));
    } catch {
      return null;
    }
  };

  const claims = () => {
    const token = storage.read();
    const hasToken = Boolean(token);
    if (!hasToken) return null;

    return decodeClaims(token);
  };

  const isAuthenticated = () => {
    const current = claims();
    const hasClaims = Boolean(current);
    if (!hasClaims) return false;

    return current.exp * 1000 > Date.now();
  };

  const currentPage = () => `${location.pathname.split('/').pop() || 'index.html'}${location.search}`;

  const redirectToLogin = () => location.replace(`login.html?next=${encodeURIComponent(currentPage())}`);

  const requireLogin = () => {
    const allowed = isAuthenticated();
    if (!allowed) redirectToLogin();
  };

  // Token recusado pela API: descarta a sessão local antes de voltar ao login.
  const expire = () => {
    storage.remove();
    redirectToLogin();
  };

  const nextPage = () => {
    const next = new URLSearchParams(location.search).get('next') || '';
    const isSafe = SAFE_NEXT.test(next);
    return isSafe ? next : 'index.html';
  };

  const signIn = (token) => storage.write(token);

  const signOut = () => {
    storage.remove();
    location.replace('login.html');
  };

  const bindNavbar = () => {
    const username = claims()?.sub ?? '';
    document.querySelectorAll('[data-slot="username"]').forEach((el) => {
      el.textContent = username;
    });
    document.querySelectorAll('[data-action="logout"]').forEach((el) => el.addEventListener('click', signOut));
  };

  document.addEventListener('DOMContentLoaded', bindNavbar);

  return {
    token: storage.read,
    isAuthenticated,
    requireLogin,
    expire,
    nextPage,
    signIn,
    signOut,
  };
})();
