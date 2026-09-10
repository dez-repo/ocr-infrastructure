'use strict';

(() => {
  const OTHER_OPTION_VALUE = '__other__';

  const alertBox = document.getElementById('alertBox');
  const form = document.getElementById('ocrForm');
  const assetSelect = document.getElementById('fieldAssetSelect');
  const manualCodeWrapper = document.getElementById('manualCodeWrapper');
  const manualCodeField = document.getElementById('fieldManualCode');
  const dropzone = document.getElementById('dropzone');
  const imageField = document.getElementById('fieldImage');
  const imagePreview = document.getElementById('imagePreview');
  const rotationField = document.getElementById('fieldRotation');
  const btnSubmit = document.getElementById('btnSubmit');
  const resultPanel = document.getElementById('resultPanel');

  const loadAssetOptions = async () => {
    try {
      const assets = await Api.listAssets();

      const options = assets
        .map((asset) => `<option value="${escapeHtml(asset.code)}">${escapeHtml(asset.code)} — ${escapeHtml(asset.type)}</option>`)
        .join('');

      assetSelect.innerHTML = `
        <option value="" disabled selected>Selecione um ativo…</option>
        ${options}
        <option value="${OTHER_OPTION_VALUE}">Outro (digitar código)</option>
      `;
    } catch (err) {
      assetSelect.innerHTML = `<option value="${OTHER_OPTION_VALUE}" selected>Outro (digitar código)</option>`;
      manualCodeWrapper.classList.remove('d-none');
      showAlert(alertBox, 'Não foi possível carregar os ativos cadastrados — informe o código manualmente.', 'warning');
    }
  };

  const resolveAssetCode = () => {
    const isManual = assetSelect.value === OTHER_OPTION_VALUE;
    return isManual ? manualCodeField.value.trim() : assetSelect.value;
  };

  assetSelect.addEventListener('change', () => {
    const isManual = assetSelect.value === OTHER_OPTION_VALUE;
    manualCodeWrapper.classList.toggle('d-none', !isManual);
    manualCodeField.required = isManual;
  });

  dropzone.addEventListener('click', () => imageField.click());

  imageField.addEventListener('change', () => {
    const [file] = imageField.files;
    const hasFile = Boolean(file);
    if (!hasFile) return;

    imagePreview.src = URL.createObjectURL(file);
    imagePreview.classList.remove('d-none');
  });

  const fieldsTable = (fields) => {
    const entries = Object.entries(fields || {}).filter(([, value]) => value !== null && value !== undefined);
    const hasFields = entries.length > 0;

    if (!hasFields) {
      return '<p class="text-im-muted mb-0">Nenhum campo foi extraído da placa.</p>';
    }

    const rows = entries
      .map(([key, value]) => `
        <tr>
          <td class="field-key">${escapeHtml(key)}</td>
          <td>${escapeHtml(value)}</td>
        </tr>
      `)
      .join('');

    return `<table class="table table-sm mb-0"><tbody>${rows}</tbody></table>`;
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

  const renderResult = (job, images) => {
    const hasImages = Boolean(images);

    const imagesHtml = hasImages
      ? `
        <div class="row g-3 mt-1">
          <div class="col-6">
            <p class="text-im-muted mb-1 small">Original</p>
            <img src="${images.originalUrl}" class="plate-preview" alt="Imagem original" />
          </div>
          <div class="col-6">
            <p class="text-im-muted mb-1 small">Processada</p>
            <img src="${images.processedUrl}" class="plate-preview" alt="Imagem processada" />
          </div>
        </div>
      `
      : '';

    resultPanel.innerHTML = `
      <div class="card card-im">
        <div class="card-body">
          <div class="d-flex justify-content-between align-items-start mb-3">
            <div>
              <h5 class="mb-1">${escapeHtml(job.assetCode)}</h5>
              <span class="text-im-muted small">job ${escapeHtml(job.id)}</span>
            </div>
            ${statusBadge(job.status)}
          </div>
          ${fieldsTable(job.fields)}
          ${imagesHtml}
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

  const submitForm = async (event) => {
    event.preventDefault();
    clearAlert(alertBox);

    const assetCode = resolveAssetCode();
    const [file] = imageField.files;

    const isMissingCode = !assetCode;
    const isMissingFile = !file;
    if (isMissingCode || isMissingFile) {
      showAlert(alertBox, 'Selecione um ativo e uma foto antes de enviar.', 'warning');
      return;
    }

    btnSubmit.disabled = true;
    renderLoading();

    try {
      const imageBase64 = await fileToBase64(file);
      const created = await Api.processPlate({
        assetCode,
        imageBase64,
        contentType: file.type || 'image/png',
        rotation: Number(rotationField.value) || 0,
      });

      const job = await Api.getJob(created.id);
      renderResult(job, job.images);
    } catch (err) {
      renderEmptyState();
      showAlert(alertBox, friendlyErrorMessage(err));
    } finally {
      btnSubmit.disabled = false;
    }
  };

  form.addEventListener('submit', submitForm);

  renderEmptyState();
  loadAssetOptions();
})();
