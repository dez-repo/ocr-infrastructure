'use strict';

// Cliente HTTP do sensor do gêmeo digital Forzy (contrato GET /get_s1).
// `fetch` é injetável para testes sem rede; timeout curto porque a leitura é ao vivo.
const TELEMETRY_TIMEOUT_MS = 3000;

export const TwinService = (dependencies) => {
  const {
    env: {
      app: { twinTelemetryUrl },
    },
    fetch = globalThis.fetch,
  } = dependencies;

  const readTelemetry = async () => {
    const isConfigured = Boolean(twinTelemetryUrl);
    if (!isConfigured) {
      throw new Error('twin telemetry: TWIN_TELEMETRY_URL is not configured');
    }

    const response = await fetch(twinTelemetryUrl, { signal: AbortSignal.timeout(TELEMETRY_TIMEOUT_MS) });

    const failed = !response.ok;
    if (failed) {
      throw new Error(`twin telemetry ${response.status}`);
    }

    return response.json();
  };

  return { readTelemetry };
};
