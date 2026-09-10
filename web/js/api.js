'use strict';

// Cliente HTTP fino sobre o gateway. Anexa o token de login; um 401 em rota
// protegida encerra a sessão e volta para o login.
const ApiClient = (baseUrl, auth) => {
  const authorization = () => {
    const token = auth.token();
    return token ? { authorization: `Bearer ${token}` } : {};
  };

  const request = async (path, { method = 'GET', body, isPublic = false } = {}) => {
    const hasBody = body !== undefined;

    const response = await fetch(`${baseUrl}${path}`, {
      method,
      headers: {
        ...(hasBody ? { 'content-type': 'application/json' } : {}),
        ...(isPublic ? {} : authorization()),
      },
      body: hasBody ? JSON.stringify(body) : undefined,
    });

    const payload = await response.json().catch(() => ({}));

    const sessionRejected = response.status === 401 && !isPublic;
    if (sessionRejected) {
      auth.expire();
    }

    const failed = !response.ok;
    if (failed) {
      const error = new Error(payload.message || `Erro HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }

    return payload;
  };

  const query = (params = {}) => {
    const entries = Object.entries(params).filter(([, value]) => Boolean(value));
    const hasEntries = entries.length > 0;
    if (!hasEntries) return '';

    return `?${new URLSearchParams(entries).toString()}`;
  };

  const assetPath = (code) => `/v1/assets/${encodeURIComponent(code)}`;

  return {
    login: (username, password) =>
      request('/v1/auth/login', { method: 'POST', body: { username, password }, isPublic: true }),

    listAssets: () => request('/v1/assets'),
    getAsset: (code) => request(assetPath(code)),
    getTelemetry: (code) => request(`${assetPath(code)}/telemetry`),
    createAsset: (data) => request('/v1/assets', { method: 'POST', body: data }),
    updateAsset: (code, data) => request(assetPath(code), { method: 'PUT', body: data }),
    deleteAsset: (code) => request(assetPath(code), { method: 'DELETE' }),

    processPlate: (data) => request('/v1/ocr', { method: 'POST', body: data }),
    getJob: (id) => request(`/v1/ocr/${encodeURIComponent(id)}`),
    listJobs: (assetCode) => request(`/v1/ocr${query({ assetCode })}`),
  };
};

const Api = ApiClient(window.API_BASE_URL, Auth);
