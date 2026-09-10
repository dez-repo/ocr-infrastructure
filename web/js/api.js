'use strict';

// Cliente HTTP fino sobre o gateway. Uma função por chamada, sem estado
// escondido; erros de HTTP viram exceções com `status` anexado.
const ApiClient = (baseUrl) => {
  const request = async (path, options = {}) => {
    const response = await fetch(`${baseUrl}${path}`, {
      headers: { 'content-type': 'application/json', ...(options.headers || {}) },
      ...options,
    });

    const body = await response.json().catch(() => ({}));
    const failed = !response.ok;

    if (failed) {
      const error = new Error(body.message || `Erro HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }

    return body;
  };

  const query = (params = {}) => {
    const entries = Object.entries(params).filter(([, value]) => Boolean(value));
    const hasEntries = entries.length > 0;
    if (!hasEntries) return '';

    return `?${new URLSearchParams(entries).toString()}`;
  };

  return {
    listAssets: () => request('/v1/assets'),
    getAsset: (code) => request(`/v1/assets/${encodeURIComponent(code)}`),
    createAsset: (data) => request('/v1/assets', { method: 'POST', body: JSON.stringify(data) }),
    updateAsset: (code, data) =>
      request(`/v1/assets/${encodeURIComponent(code)}`, { method: 'PUT', body: JSON.stringify(data) }),
    deleteAsset: (code) => request(`/v1/assets/${encodeURIComponent(code)}`, { method: 'DELETE' }),

    processPlate: (data) => request('/v1/ocr', { method: 'POST', body: JSON.stringify(data) }),
    getJob: (id) => request(`/v1/ocr/${encodeURIComponent(id)}`),
    listJobs: (assetCode) => request(`/v1/ocr${query({ assetCode })}`),
  };
};

const Api = ApiClient(window.API_BASE_URL);
