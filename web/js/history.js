'use strict';

(() => {
  const alertBox = document.getElementById('alertBox');
  const tableBody = document.getElementById('historyTableBody');
  const filterAsset = document.getElementById('filterAsset');
  const jobModalEl = document.getElementById('jobModal');
  const jobModalTitle = document.getElementById('jobModalTitle');
  const jobModalBody = document.getElementById('jobModalBody');

  const jobModal = new bootstrap.Modal(jobModalEl);

  const mainFieldsSummary = (fields) => {
    const entries = Object.entries(fields || {}).filter(([, value]) => value);
    const hasFields = entries.length > 0;

    if (!hasFields) return '—';

    return entries
      .slice(0, 3)
      .map(([key, value]) => `${escapeHtml(key)}: ${escapeHtml(value)}`)
      .join(' · ');
  };

  const rowHtml = (job) => `
    <tr>
      <td>${formatDate(job.createdAt)}</td>
      <td class="fw-semibold">${escapeHtml(job.assetCode)}</td>
      <td>${statusBadge(job.status)}</td>
      <td class="text-im-muted small">${mainFieldsSummary(job.fields)}</td>
      <td class="text-end">
        <button class="btn btn-sm btn-outline-secondary btn-view" data-id="${escapeHtml(job.id)}">
          <i class="bi bi-eye"></i> Ver
        </button>
      </td>
    </tr>
  `;

  const renderJobs = (jobs) => {
    const isEmpty = jobs.length === 0;
    if (isEmpty) {
      tableBody.innerHTML =
        '<tr><td colspan="5" class="text-center text-im-muted py-4">Nenhuma leitura registrada ainda.</td></tr>';
      return;
    }

    tableBody.innerHTML = jobs.map(rowHtml).join('');
  };

  const loadJobs = async () => {
    try {
      const jobs = await Api.listJobs(filterAsset.value);
      renderJobs(jobs);
    } catch (err) {
      showAlert(alertBox, friendlyErrorMessage(err));
      tableBody.innerHTML = '<tr><td colspan="5" class="text-center text-danger py-4">Falha ao carregar.</td></tr>';
    }
  };

  const loadAssetFilterOptions = async () => {
    try {
      const assets = await Api.listAssets();
      const options = assets.map((asset) => `<option value="${escapeHtml(asset.code)}">${escapeHtml(asset.code)}</option>`);
      filterAsset.insertAdjacentHTML('beforeend', options.join(''));
    } catch (err) {
      // Filtro é um extra; se os ativos não carregarem, o histórico ainda funciona sem ele.
    }
  };

  const fieldsTable = (fields) => {
    const entries = Object.entries(fields || {}).filter(([, value]) => value !== null && value !== undefined);
    const hasFields = entries.length > 0;

    if (!hasFields) return '<p class="text-im-muted mb-0">Nenhum campo foi extraído.</p>';

    const rows = entries
      .map(([key, value]) => `<tr><td class="field-key">${escapeHtml(key)}</td><td>${escapeHtml(value)}</td></tr>`)
      .join('');

    return `<table class="table table-sm mb-0"><tbody>${rows}</tbody></table>`;
  };

  const openJobDetail = async (id) => {
    jobModalTitle.textContent = 'Carregando…';
    jobModalBody.innerHTML = '<div class="text-center py-4"><div class="spinner-border text-im-teal"></div></div>';
    jobModal.show();

    try {
      const job = await Api.getJob(id);
      const hasImages = Boolean(job.images);

      jobModalTitle.textContent = `${job.assetCode} — ${formatDate(job.createdAt)}`;
      jobModalBody.innerHTML = `
        <div class="mb-3">${statusBadge(job.status)}</div>
        ${fieldsTable(job.fields)}
        ${
          hasImages
            ? `
              <div class="row g-3 mt-3">
                <div class="col-6">
                  <p class="text-im-muted mb-1 small">Original</p>
                  <img src="${job.images.originalUrl}" class="plate-preview" alt="Imagem original" />
                </div>
                <div class="col-6">
                  <p class="text-im-muted mb-1 small">Processada</p>
                  <img src="${job.images.processedUrl}" class="plate-preview" alt="Imagem processada" />
                </div>
              </div>
            `
            : ''
        }
      `;
    } catch (err) {
      jobModalTitle.textContent = 'Erro';
      jobModalBody.innerHTML = `<div class="alert alert-danger mb-0">${friendlyErrorMessage(err)}</div>`;
    }
  };

  tableBody.addEventListener('click', (event) => {
    const viewBtn = event.target.closest('.btn-view');
    if (viewBtn) openJobDetail(viewBtn.dataset.id);
  });

  filterAsset.addEventListener('change', loadJobs);

  loadAssetFilterOptions();
  loadJobs();
})();
