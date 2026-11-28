export const Auth = (dependencies) => {
  const {
    env: {
      auth: { username: expectedUsername, password: expectedPassword, tokenTtlSeconds },
    },
    logger,
    token,
  } = dependencies;

  logger.trace('UseCase::Auth - start');

  // Login simples: um único par usuário/senha vindo do ambiente (AUTH_USERNAME/AUTH_PASSWORD).
  const login = async ({ data, onFinish }) => {
    const { username, password } = data;

    const isConfigured = Boolean(expectedUsername && expectedPassword);
    if (!isConfigured) {
      logger.error('login unavailable - AUTH_USERNAME/AUTH_PASSWORD not configured');
      return onFinish.SERVICE_UNAVAILABLE('Login is not configured');
    }

    const validUsername = token.matches(username, expectedUsername);
    const validPassword = token.matches(password, expectedPassword);
    const isValid = validUsername && validPassword;
    if (!isValid) {
      logger.warn(`login refused - ${username}`);
      return onFinish.UNAUTHORIZED('Invalid username or password');
    }

    return onFinish.OK({
      token: token.sign({ sub: username }),
      expiresIn: tokenTtlSeconds,
      user: { username },
    });
  };

  return { login };
};
