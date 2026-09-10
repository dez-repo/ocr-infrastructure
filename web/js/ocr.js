'use strict';

(() => {
  const AUTO_OPTION_VALUE = '__auto__';
  const OTHER_OPTION_VALUE = '__other__';
  const LOCATION_TIMEOUT_MS = 10000;

  const alertBox = document.getElementById('alertBox');
  const form = document.getElementById('ocrForm');
  const assetSelect = document.getElementById('fieldAssetSelect');
  const manualCodeWrapper = document.getElementById('manualCodeWrapper');
  const manualCodeField = document.getElementById('fieldManualCode');
  const dropzone = document.getElementById('dropzone');
  const imageField = document.getElementById('fieldImage');
  const imagePreview = document.getElementById('imagePreview');
  const locationStatus = document.getElementById('locationStatus');
  const rotationField = document.getElementById('fieldRotation');
  const btnSubmit = document.getElementById('btnSubmit');
  const resultPanel = document.getElementById('resultPanel');

  // Mensagens específicas desta tela (sobrepõem as genéricas de ui.js).
  const OCR_ERROR_MESSAGES = {
    424: 'A leitura OCR falhou ao processar a placa. Tente uma foto mais nítida.',
  };

  const ocrErrorMessage = (err) => OCR_ERROR_MESSAGES[err.status] || friendlyErrorMessage(err);

  // ── Geolocalização do aparelho ─────────────────────────────────────────
  const GEOLOCATION_ERRORS = { 1: 'permissão negada', 2: 'posição indisponível', 3: 'tempo esgotado' };

  // Pedido de localização em andamento: disparado ao escolher a foto, aguardado no envio.
  let locationRequest = Promise.resolve({ error: 'nenhuma foto escolhida' });

  const requestLocation = () =>
    new Promise((resolve) => {
      const isSecure = window.isSecureContext;
      if (!isSecure) {
        resolve({ error: 'o navegador só libera a localização em HTTPS' });
        return;
      }

      const isSupported = 'geolocation' in navigator;
      if (!isSupported) {
        resolve({ error: 'navegador sem geolocalização' });
        return;
      }

      navigator.geolocation.getCurrentPosition(
        ({ coords, timestamp }) =>
          resolve({
            location: {
              latitude: coords.latitude,
              longitude: coords.longitude,
              accuracy: coords.accuracy,
              capturedAt: new Date(timestamp).toISOString(),
            },
          }),
        (err) => resolve({ error: GEOLOCATION_ERRORS[err.code] || err.message }),
        { enableHighAccuracy: true, timeout: LOCATION_TIMEOUT_MS, maximumAge: 0 },
      );
    });

  const LOCATION_STATES = {
    pending: () => '<i class="bi bi-hourglass-split"></i> Obtendo a localização do aparelho…',
    captured: ({ location }) =>
      `<i class="bi bi-geo-alt-fill text-im-teal"></i> Localização capturada: <a href="${mapUrl(location)}" target="_blank" rel="noopener">${formatLocation(location)}</a>`,
    failed: ({ error }) =>
      `<i class="bi bi-exclamation-triangle text-warning"></i> Sem localização (${escapeHtml(error)}) — a leitura segue sem ela.`,
  };

  const renderLocation = (state, result = {}) => {
    locationStatus.innerHTML = LOCATION_STATES[state](result);
  };

  const captureLocation = () => {
    renderLocation('pending');
    locationRequest = requestLocation();
    locationRequest.then((result) => renderLocation(result.location ? 'captured' : 'failed', result));
  };

  // ── Escolha do ativo ───────────────────────────────────────────────────
  const loadAssetOptions = async () => {
    const autoOption = `<option value="${AUTO_OPTION_VALUE}" selected>Identificar pela placa (automático)</option>`;
    const otherOption = `<option value="${OTHER_OPTION_VALUE}">Outro (digitar código)</option>`;

    try {
      const assets = await Api.listAssets();
      const options = assets
        .map((asset) => {
          const twinLabel = asset.digitalTwin ? ' · Digital Twin' : '';
          return `<option value="${escapeHtml(asset.code)}">${escapeHtml(asset.code)} — ${escapeHtml(asset.type)}${twinLabel}</option>`;
        })
        .join('');

      assetSelect.innerHTML = `${autoOption}<optgroup label="Ativos cadastrados">${options}</optgroup>${otherOption}`;
    } catch (err) {
      assetSelect.innerHTML = `${autoOption}${otherOption}`;
      showAlert(alertBox, 'Não foi possível carregar os ativos cadastrados — identifique pela placa ou digite o código.', 'warning');
    }
  };

  // Valor do select -> código enviado à API (undefined = identificar pela placa).
  const MANUAL_CODE_RESOLVERS = {
    [AUTO_OPTION_VALUE]: () => undefined,
    [OTHER_OPTION_VALUE]: () => manualCodeField.value.trim(),
  };

  const resolveManualCode = () => {
    const resolver = MANUAL_CODE_RESOLVERS[assetSelect.value];
    return resolver ? resolver() : assetSelect.value;
  };

  assetSelect.addEventListener('change', () => {
    const isManual = assetSelect.value === OTHER_OPTION_VALUE;
    manualCodeWrapper.classList.toggle('d-none', !isManual);
  });

  // ── Foto ───────────────────────────────────────────────────────────────
  dropzone.addEventListener('click', () => imageField.click());

  imageField.addEventListener('change', () => {
    const [file] = imageField.files;
    const hasFile = Boolean(file);
    if (!hasFile) return;

    imagePreview.src = URL.createObjectURL(file);
    imagePreview.classList.remove('d-none');
    captureLocation();
  });

  // ── Resultado ──────────────────────────────────────────────────────────
  const IDENTIFICATION_TITLES = {
    ocr: 'Ativo identificado pela placa',
    manual: 'Ativo selecionado pelo operador',
    none: 'Ativo não identificado',
  };

  const locationLine = (location) => {
    const isKnown = hasLocation(location);
    if (!isKnown) return '<span class="text-im-muted"><i class="bi bi-geo"></i> Sem geolocalização</span>';

    return `<i class="bi bi-geo-alt-fill text-im-teal"></i> <a href="${mapUrl(location)}" target="_blank" rel="noopener">${formatLocation(location)}</a>`;
  };

  const mismatchNotice = (job) => {
    const readCode = job.fields?.asset_code;
    const isMismatch = job.identifiedBy === 'manual' && Boolean(readCode) && readCode !== job.assetCode;
    if (!isMismatch) return '';

    return `
      <div class="alert alert-warning small py-2 mt-3 mb-0">
        <i class="bi bi-exclamation-triangle"></i> A placa indica <strong>${escapeHtml(readCode)}</strong>,
        mas o ativo selecionado foi <strong>${escapeHtml(job.assetCode)}</strong>.
      </div>`;
  };

  // Próximo passo depois da leitura: dashboard do ativo, cadastro ou nova tentativa.
  const nextStep = (job, asset) => {
    const isRegistered = Boolean(asset);
    if (isRegistered) {
      const twinLabel = asset.digitalTwin ? ' · telemetria ao vivo' : '';
      return `
        <a href="${dashboardUrl(asset.code)}" class="btn btn-im w-100 mt-3">
          <i class="bi bi-speedometer2"></i> Abrir dashboard do ativo ${escapeHtml(asset.code)}${twinLabel}
        </a>`;
    }

    const hasCode = Boolean(job.assetCode);
    if (hasCode) {
      return `
        <div class="alert alert-info small mt-3 mb-0">
          Ativo <strong>${escapeHtml(job.assetCode)}</strong> ainda não cadastrado.
          <a href="assets.html?new=${encodeURIComponent(job.assetCode)}">Cadastrar agora</a> para ver o dashboard.
        </div>`;
    }

    return `
      <div class="alert alert-warning small mt-3 mb-0">
        Não foi possível identificar o ativo pela placa. Selecione-o manualmente e envie novamente.
      </div>`;
  };

  const renderLoading = () => {
    resultPanel.innerHTML = `
      <div class="card card-im">
        <div class="card-body text-center py-5">
          <div class="spinner-border text-im-teal" role="status"></div>
          <p class="text-im-muted mt-3 mb-0">Processando leitura da placa…</p>
        </div>
      </div>
    `;
  };

  const renderResult = (job, asset) => {
    const operatorLabel = job.operator ? ` · por ${escapeHtml(job.operator)}` : '';

    resultPanel.innerHTML = `
      <div class="card card-im">
        <div class="card-body">
          <div class="d-flex justify-content-between align-items-start mb-2">
            <div>
              <span class="text-im-muted small">${IDENTIFICATION_TITLES[job.identifiedBy] || IDENTIFICATION_TITLES.manual}</span>
              <h5 class="mb-1">${escapeHtml(job.assetCode || '—')}</h5>
              <span class="text-im-muted small">job ${escapeHtml(job.id)}${operatorLabel}</span>
            </div>
            ${statusBadge(job.status)}
          </div>
          <p class="small mb-3">${locationLine(job.location)}</p>
          ${fieldsTable(job.fields)}
          ${imagesPair(job.images)}
          ${mismatchNotice(job)}
          ${nextStep(job, asset)}
        </div>
      </div>
    `;
  };

  const renderEmptyState = () => {
    resultPanel.innerHTML = `
      <div class="card card-im">
        <div class="card-body text-center py-5 text-im-muted">
          <i class="bi bi-image fs-1"></i>
          <p class="mb-0 mt-2">O resultado da leitura aparece aqui.</p>
        </div>
      </div>
    `;
  };

  const findAsset = async (assetCode) => {
    const hasCode = Boolean(assetCode);
    if (!hasCode) return null;

    return Api.getAsset(assetCode).catch(() => null);
  };

  const submitForm = async (event) => {
    event.preventDefault();
    clearAlert(alertBox);

    const [file] = imageField.files;
    const manualCode = resolveManualCode();

    const isMissingFile = !file;
    if (isMissingFile) {
      showAlert(alertBox, 'Tire ou escolha uma foto da placa antes de enviar.', 'warning');
      return;
    }

    const isOtherWithoutCode = assetSelect.value === OTHER_OPTION_VALUE && !manualCode;
    if (isOtherWithoutCode) {
      showAlert(alertBox, 'Digite o código do ativo ou escolha outra opção.', 'warning');
      return;
    }

    btnSubmit.disabled = true;
    renderLoading();

    try {
      const [imageBase64, { location }] = await Promise.all([fileToBase64(file), locationRequest]);

      const created = await Api.processPlate(
        compact({
          assetCode: manualCode,
          imageBase64,
          contentType: file.type || 'image/png',
          rotation: Number(rotationField.value) || 0,
          location,
        }),
      );

      const [job, asset] = await Promise.all([Api.getJob(created.id), findAsset(created.assetCode)]);
      renderResult(job, asset);
    } catch (err) {
      renderEmptyState();
      showAlert(alertBox, ocrErrorMessage(err));
    } finally {
      btnSubmit.disabled = false;
    }
  };

  form.addEventListener('submit', submitForm);

  renderEmptyState();
  loadAssetOptions();
})();
