'use strict';

(() => {
  const POLL_INTERVAL_MS = 2000;
  const MAX_POINTS = 40;
  const TOAST_DURATION_MS = 8000;

  // Métricas do contrato /get_s1 do Forzy: rótulo, unidade e eixo do gráfico.
  const METRICS = {
    temperature: { label: 'Temperatura', unit: '°C', icon: 'bi-thermometer-half', color: '#ef4444', axis: 'yTemperature', digits: 0 },
    velocity: { label: 'Velocidade', unit: 'mm/s', icon: 'bi-activity', color: '#0d9488', axis: 'yMotion', digits: 2 },
    acceleration: { label: 'Aceleração', unit: '', icon: 'bi-speedometer2', color: '#f59e0b', axis: 'yMotion', digits: 2 },
  };

  // S1 e S2 medem o mesmo motor: mesma cor por métrica, S2 tracejado.
  const SENSORS = {
    1: { label: 'S1', dash: [] },
    2: { label: 'S2', dash: [6, 4] },
  };

  const ANOMALY_METRICS = { temperatura: 'Temperatura', velocidade: 'Velocidade', aceleracao: 'Aceleração' };

  const code = new URLSearchParams(location.search).get('code');

  const hasCode = Boolean(code);
  if (!hasCode) {
    location.replace('assets.html');
    return;
  }

  const els = {
    alertBox: document.getElementById('alertBox'),
    anomalyBox: document.getElementById('anomalyBox'),
    toastArea: document.getElementById('toastArea'),
    title: document.getElementById('assetTitle'),
    subtitle: document.getElementById('assetSubtitle'),
    twinBadge: document.getElementById('twinBadge'),
    twinSection: document.getElementById('twinSection'),
    noTwinNotice: document.getElementById('noTwinNotice'),
    metricCards: document.getElementById('metricCards'),
    telemetryUpdated: document.getElementById('telemetryUpdated'),
    frameCard: document.getElementById('twinDashboardCard'),
    frame: document.getElementById('twinFrame'),
    frameLink: document.getElementById('twinDashboardLink'),
    readingsBody: document.getElementById('readingsBody'),
  };

  const twinDashboardUrl = String(window.TWIN_DASHBOARD_URL || '').replace(/\/$/, '');

  // Estado da tela: janela de pontos do gráfico, última leitura plotada,
  // última anomalia notificada e trava contra polls sobrepostos.
  let points = [];
  let lastReadingKey = null;
  let lastAnomalyKey = null;
  let chart = null;
  let pollInFlight = false;

  const formatValue = (value, digits) => (Number.isFinite(value) ? value.toFixed(digits) : '—');

  // ── Ativo ──────────────────────────────────────────────────────────────
  const renderAsset = (asset) => {
    const identity = [asset.manufacturer, asset.model].filter(Boolean).join(' ');
    const details = [identity, asset.sector].filter(Boolean).join(' · ');

    els.title.textContent = `${asset.code} · ${asset.type}`;
    els.subtitle.textContent = details || 'Sem detalhes cadastrados';
    els.twinBadge.innerHTML = asset.digitalTwin
      ? '<span class="badge badge-twin fs-6"><i class="bi bi-broadcast"></i> Digital Twin conectado</span>'
      : '<span class="badge text-bg-light border">Sem Digital Twin</span>';
    document.title = `${asset.code} · Dashboard · Intelligent Machine`;
  };

  // ── Telemetria ao vivo ─────────────────────────────────────────────────
  const sensorValues = (key, telemetry) =>
    (telemetry.sensors || [])
      .map(({ sensor, readings }) => `${SENSORS[sensor]?.label ?? `S${sensor}`} ${formatValue(readings[key], METRICS[key].digits)}`)
      .join(' · ');

  const metricCard = (key, telemetry) => {
    const metric = METRICS[key];

    return `
      <div class="col-md-6 col-xl-3">
        <div class="card card-im h-100">
          <div class="card-body">
            <div class="d-flex justify-content-between align-items-center mb-2">
              <span class="text-im-muted small text-uppercase fw-semibold">
                <i class="bi ${metric.icon}" style="color:${metric.color}"></i> ${metric.label}
              </span>
              ${levelBadge(telemetry.levels[key])}
            </div>
            <div class="metric-value">${formatValue(telemetry.readings[key], metric.digits)}<span class="metric-unit">${metric.unit}</span></div>
            <div class="small text-im-muted">${sensorValues(key, telemetry)}</div>
          </div>
        </div>
      </div>`;
  };

  const statusCard = (telemetry) => {
    const hasAlerts = telemetry.alerts.length > 0;
    const alertsHtml = hasAlerts
      ? `<ul class="small mb-0 ps-3">${telemetry.alerts.map((alert) => `<li>${escapeHtml(alert)}</li>`).join('')}</ul>`
      : '<p class="small text-im-muted mb-0">Sem alertas ativos.</p>';

    return `
      <div class="col-md-6 col-xl-3">
        <div class="card card-im h-100">
          <div class="card-body">
            <div class="d-flex justify-content-between align-items-center mb-2">
              <span class="text-im-muted small text-uppercase fw-semibold"><i class="bi bi-shield-check"></i> Estado do motor</span>
              ${levelBadge(telemetry.status)}
            </div>
            ${alertsHtml}
          </div>
        </div>
      </div>`;
  };

  const renderTelemetry = (telemetry) => {
    const cards = Object.keys(METRICS).map((key) => metricCard(key, telemetry)).join('');
    els.metricCards.innerHTML = `${cards}${statusCard(telemetry)}`;
    els.telemetryUpdated.textContent = `motor = média de S1 e S2 · atualizado às ${new Date(telemetry.receivedAt).toLocaleTimeString('pt-BR')}`;
  };

  const renderSignalLost = (message) => {
    els.metricCards.innerHTML = `
      <div class="col-12">
        <div class="alert alert-warning mb-0"><i class="bi bi-wifi-off"></i> Sem sinal do gêmeo digital: ${escapeHtml(message)}</div>
      </div>`;
  };

  // ── Anomalias (XGBoost) ────────────────────────────────────────────────
  const notify = (message) => {
    const toast = document.createElement('div');
    toast.className = 'toast show align-items-center text-bg-danger border-0';
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
      <div class="d-flex">
        <div class="toast-body"><i class="bi bi-exclamation-octagon"></i> ${escapeHtml(message)}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" aria-label="Fechar"></button>
      </div>`;
    toast.querySelector('button').addEventListener('click', () => toast.remove());
    els.toastArea.appendChild(toast);
    setTimeout(() => toast.remove(), TOAST_DURATION_MS);
  };

  const anomalyLine = ({ sensor, metric, value, expected, score }) =>
    `S${sensor} · ${ANOMALY_METRICS[metric] ?? metric}: ${value} (esperado ${expected}, score ${score})`;

  const ANOMALY_STATES = {
    unavailable: () => '<i class="bi bi-cpu"></i> Detector de anomalias indisponível.',
    learning: (anomaly) => `<i class="bi bi-hourglass-split"></i> XGBoost aprendendo o comportamento do motor (${anomaly.samples} leituras por sensor).`,
    clear: (anomaly) => `<i class="bi bi-cpu text-im-teal"></i> XGBoost: sem anomalias · ${anomaly.samples} leituras por sensor analisadas.`,
  };

  const anomalyState = (anomaly) => {
    const isUnavailable = !anomaly;
    if (isUnavailable) return 'unavailable';

    const isLearning = !anomaly.ready;
    if (isLearning) return 'learning';

    return anomaly.isAnomaly ? 'anomaly' : 'clear';
  };

  const renderAnomaly = (anomaly, readingKey) => {
    const state = anomalyState(anomaly);

    const isAnomaly = state === 'anomaly';
    if (!isAnomaly) {
      els.anomalyBox.innerHTML = `<p class="small text-im-muted mb-3">${ANOMALY_STATES[state](anomaly)}</p>`;
      return;
    }

    const lines = anomaly.anomalies.map(anomalyLine);
    els.anomalyBox.innerHTML = `
      <div class="alert alert-danger mb-3">
        <strong><i class="bi bi-exclamation-octagon"></i> Anomalia detectada (XGBoost)</strong>
        <ul class="small mb-0 mt-1 ps-3">${lines.map((line) => `<li>${escapeHtml(line)}</li>`).join('')}</ul>
      </div>`;

    const isNewAnomaly = readingKey !== lastAnomalyKey;
    if (!isNewAnomaly) return;

    lastAnomalyKey = readingKey;
    notify(`Anomalia no motor ${code}: ${lines.join(' | ')}`);
  };

  // ── Gráfico ────────────────────────────────────────────────────────────
  const createChart = () =>
    new Chart(document.getElementById('telemetryChart'), {
      type: 'line',
      data: {
        labels: [],
        datasets: Object.entries(METRICS).flatMap(([metricKey, metric]) =>
          Object.entries(SENSORS).map(([sensorId, sensor]) => ({
            label: `${metric.label} ${sensor.label}${metric.unit ? ` (${metric.unit})` : ''}`,
            metricKey,
            sensorId,
            data: [],
            borderColor: metric.color,
            backgroundColor: metric.color,
            borderDash: sensor.dash,
            yAxisID: metric.axis,
            tension: 0.3,
            pointRadius: 0,
            borderWidth: 2,
            spanGaps: true,
          })),
        ),
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        scales: {
          x: { ticks: { maxTicksLimit: 6 } },
          yTemperature: { type: 'linear', position: 'left', title: { display: true, text: '°C' } },
          yMotion: {
            type: 'linear',
            position: 'right',
            grid: { drawOnChartArea: false },
            title: { display: true, text: 'vibração' },
          },
        },
        plugins: { legend: { position: 'bottom' } },
      },
    });

  const updateChart = () => {
    chart.data.labels = points.map((point) => point.time);
    chart.data.datasets.forEach((dataset) => {
      dataset.data = points.map((point) => point.sensors[dataset.sensorId]?.[dataset.metricKey] ?? null);
    });
    chart.update('none');
  };

  // O sensor grava a cada 5 s e a tela consulta a cada 2 s: só entra no
  // gráfico a leitura que ainda não foi plotada.
  const readingKeyOf = (telemetry) => (telemetry.sensors || []).map(({ sensor, receivedAt }) => `${sensor}@${receivedAt}`).join('|');

  const toPoint = (telemetry) => ({
    time: new Date(telemetry.receivedAt).toLocaleTimeString('pt-BR'),
    sensors: Object.fromEntries((telemetry.sensors || []).map(({ sensor, readings }) => [sensor, readings])),
  });

  const pollTelemetry = async () => {
    const isBusy = pollInFlight;
    if (isBusy) return;

    pollInFlight = true;

    try {
      const telemetry = await Api.getTelemetry(code);
      const readingKey = readingKeyOf(telemetry);

      renderTelemetry(telemetry);
      renderAnomaly(telemetry.anomaly, readingKey);

      const isNewReading = readingKey !== lastReadingKey;
      if (!isNewReading) return;

      lastReadingKey = readingKey;
      points = [...points, toPoint(telemetry)].slice(-MAX_POINTS);
      updateChart();
    } catch (err) {
      renderSignalLost(friendlyErrorMessage(err));
    } finally {
      pollInFlight = false;
    }
  };

  // ── Dashboard do Forzy (Streamlit) ─────────────────────────────────────
  const showTwinDashboard = () => {
    const hasDashboard = Boolean(twinDashboardUrl);
    if (!hasDashboard) {
      els.frameCard.classList.add('d-none');
      return;
    }

    els.frame.src = `${twinDashboardUrl}/?embed=true`;
    els.frameLink.href = twinDashboardUrl;
  };

  // ── Leituras de placa deste ativo ──────────────────────────────────────
  const readingRow = (job) => `
    <tr>
      <td>${formatDate(job.createdAt)}</td>
      <td>${escapeHtml(job.operator) || '—'}</td>
      <td>${identificationBadge(job.identifiedBy)}</td>
      <td>${locationCell(job.location)}</td>
      <td class="small text-im-muted">${fieldsSummary(job.fields)}</td>
    </tr>`;

  const loadReadings = async () => {
    try {
      const jobs = await Api.listJobs(code);

      const isEmpty = jobs.length === 0;
      if (isEmpty) {
        els.readingsBody.innerHTML =
          '<tr><td colspan="5" class="text-center text-im-muted py-4">Nenhuma leitura de placa para este ativo ainda.</td></tr>';
        return;
      }

      els.readingsBody.innerHTML = jobs.slice(0, 10).map(readingRow).join('');
    } catch (err) {
      els.readingsBody.innerHTML = `<tr><td colspan="5" class="text-center text-danger py-4">${escapeHtml(friendlyErrorMessage(err))}</td></tr>`;
    }
  };

  // ── Início ─────────────────────────────────────────────────────────────
  const notFoundMessage = () =>
    `Ativo <strong>${escapeHtml(code)}</strong> não cadastrado. <a href="assets.html?new=${encodeURIComponent(code)}">Cadastrar agora</a>.`;

  const start = async () => {
    try {
      const asset = await Api.getAsset(code);
      renderAsset(asset);
      loadReadings();

      const isConnected = asset.digitalTwin;
      if (!isConnected) {
        els.noTwinNotice.classList.remove('d-none');
        return;
      }

      els.twinSection.classList.remove('d-none');
      chart = createChart();
      showTwinDashboard();
      await pollTelemetry();
      setInterval(pollTelemetry, POLL_INTERVAL_MS);
    } catch (err) {
      els.title.textContent = code;
      const isNotFound = err.status === 404;
      showAlert(els.alertBox, isNotFound ? notFoundMessage() : friendlyErrorMessage(err));
    }
  };

  start();
})();
