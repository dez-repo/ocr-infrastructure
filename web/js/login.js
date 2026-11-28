'use strict';

(() => {
  const alreadySignedIn = Auth.isAuthenticated();
  if (alreadySignedIn) {
    location.replace(Auth.nextPage());
    return;
  }

  const form = document.getElementById('loginForm');
  const alertBox = document.getElementById('alertBox');
  const btnLogin = document.getElementById('btnLogin');

  // Mensagens específicas do login (sobrepõem as genéricas de ui.js).
  const LOGIN_ERRORS = {
    400: 'Informe usuário e senha.',
    401: 'Usuário ou senha inválidos.',
    503: 'Login indisponível: credenciais não configuradas no servidor.',
  };

  const submitLogin = async (event) => {
    event.preventDefault();
    clearAlert(alertBox);

    const username = document.getElementById('fieldUsername').value.trim();
    const password = document.getElementById('fieldPassword').value;

    const isIncomplete = !username || !password;
    if (isIncomplete) {
      showAlert(alertBox, LOGIN_ERRORS[400], 'warning');
      return;
    }

    btnLogin.disabled = true;

    try {
      const { token } = await Api.login(username, password);
      Auth.signIn(token);
      location.replace(Auth.nextPage());
    } catch (err) {
      showAlert(alertBox, LOGIN_ERRORS[err.status] || friendlyErrorMessage(err));
    } finally {
      btnLogin.disabled = false;
    }
  };

  form.addEventListener('submit', submitLogin);
})();
