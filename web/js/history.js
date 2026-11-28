'use strict';

(() => {
  const alertBox = document.getElementById('alertBox');
  const tableBody = document.getElementById('historyTableBody');
  const filterAsset = document.getElementById('filterAsset');
  const jobModalEl = document.getElementById('jobModal');
  const jobModalTitle = document.getElementById('jobModalTitle');
  const jobModalBody = document.getElementById('jobModalBody');

  const jobModal = new bootstrap.Modal(jobModalEl);

  const dashboardButton = (assetCode) => {
    const hasCode = Boolean(assetCode);
    if (!hasCode) return '';

    return `
      <a class="btn btn-sm btn-outline-secondary" href="${dashboardUrl(assetCode)}" title="Dashboard do ativo">
        <i class="bi bi-speedometer2"></i>
      </a>`;
  };

  const rowHtml = (job) => `
    <tr>
      <td>${formatDate(job.createdAt)}</td>
      <td class="fw-semibold">${escapeHtml(job.assetCode) || '—'}</td>
      <td>${identificationBadge(job.identifiedBy)}</td>
      <td>${locationCell(job.location)}</td>
      <td class="text-im-muted small">${fieldsSummary(job.fields)}</td>
      <td class="text-end text-nowrap">
        ${dashboardButton(job.assetCode)}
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
        '<tr><td colspan="6" class="text-center text-im-muted py-4">Nenhuma leitura registrada ainda.</td></tr>';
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
      tableBody.innerHTML = '<tr><td colspan="6" class="text-center text-danger py-4">Falha ao carregar.</td></tr>';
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

  const detailLocation = (location) => {
    const isKnown = hasLocation(location);
    if (!isKnown) return '<span class="text-im-muted">Sem geolocalização</span>';

    return `<a href="${mapUrl(location)}" target="_blank" rel="noopener"><i class="bi bi-geo-alt-fill"></i> ${formatLocation(location)}</a>`;
  };

  const openJobDetail = async (id) => {
    jobModalTitle.textContent = 'Carregando…';
    jobModalBody.innerHTML = '<div class="text-center py-4"><div class="spinner-border text-im-teal"></div></div>';
    jobModal.show();

    try {
      const job = await Api.getJob(id);

      jobModalTitle.textContent = `${job.assetCode || 'Ativo não identificado'} — ${formatDate(job.createdAt)}`;
      jobModalBody.innerHTML = `
        <div class="d-flex flex-wrap gap-2 mb-3">
          ${statusBadge(job.status)}
          ${identificationBadge(job.identifiedBy)}
        </div>
        <dl class="row small mb-3">
          <dt class="col-sm-3 text-im-muted">Operador</dt>
          <dd class="col-sm-9">${escapeHtml(job.operator) || '—'}</dd>
          <dt class="col-sm-3 text-im-muted">Local da foto</dt>
          <dd class="col-sm-9">${detailLocation(job.location)}</dd>
        </dl>
        ${fieldsTable(job.fields)}
        ${imagesPair(job.images)}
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
