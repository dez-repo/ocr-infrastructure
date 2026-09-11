'use strict';

// Cliente HTTP do detector de anomalias (XGBoost sobre Motor_Forzy).
// `fetch` é injetável para testes sem rede.
const ANOMALY_TIMEOUT_MS = 4000;

export const AnomalyService = (dependencies) => {
  const {
    env: {
      app: { anomalyDetectorUrl },
    },
    fetch = globalThis.fetch,
  } = dependencies;

  const detect = async () => {
    const isConfigured = Boolean(anomalyDetectorUrl);
    if (!isConfigured) {
      throw new Error('anomaly detector: ANOMALY_DETECTOR_URL is not configured');
    }

    const response = await fetch(anomalyDetectorUrl, { signal: AbortSignal.timeout(ANOMALY_TIMEOUT_MS) });

    const failed = !response.ok;
    if (failed) {
      throw new Error(`anomaly detector ${response.status}`);
    }

    return response.json();
  };

  return { detect };
};
