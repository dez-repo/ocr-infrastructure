'use strict';

(() => {
  const alertBox = document.getElementById('alertBox');
  const tableBody = document.getElementById('assetsTableBody');
  const form = document.getElementById('assetForm');
  const modalEl = document.getElementById('assetModal');
  const modalTitle = document.getElementById('assetModalTitle');
  const codeField = document.getElementById('fieldCode');
  const digitalTwinField = document.getElementById('fieldDigitalTwin');
  const deleteModalEl = document.getElementById('deleteModal');
  const deleteAssetCodeEl = document.getElementById('deleteAssetCode');
  const btnConfirmDelete = document.getElementById('btnConfirmDelete');

  const assetModal = new bootstrap.Modal(modalEl);
  const deleteModal = new bootstrap.Modal(deleteModalEl);

  let editingCode = null;
  let pendingDeleteCode = null;

  const parseFieldList = (value) =>
    value
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean);

  const readForm = () => ({
    code: codeField.value.trim(),
    type: document.getElementById('fieldType').value.trim(),
    sector: document.getElementById('fieldSector').value.trim(),
    manufacturer: document.getElementById('fieldManufacturer').value.trim(),
    model: document.getElementById('fieldModel').value.trim(),
    expectedPlateFields: parseFieldList(document.getElementById('fieldExpectedPlateFields').value),
    digitalTwin: digitalTwinField.checked,
  });

  const fillForm = (asset) => {
    codeField.value = asset.code;
    document.getElementById('fieldType').value = asset.type || '';
    document.getElementById('fieldSector').value = asset.sector || '';
    document.getElementById('fieldManufacturer').value = asset.manufacturer || '';
    document.getElementById('fieldModel').value = asset.model || '';
    document.getElementById('fieldExpectedPlateFields').value = (asset.expectedPlateFields || []).join(', ');
    digitalTwinField.checked = Boolean(asset.digitalTwin);
  };

  const resetForm = () => {
    form.reset();
    codeField.disabled = false;
  };

  const twinCell = (asset) =>
    asset.digitalTwin
      ? '<span class="badge badge-twin"><i class="bi bi-broadcast"></i> conectado</span>'
      : '<span class="text-im-muted small">—</span>';

  const rowHtml = (asset) => `
    <tr>
      <td class="fw-semibold">${escapeHtml(asset.code)}</td>
      <td>${escapeHtml(asset.type)}</td>
      <td>${escapeHtml(asset.sector) || '—'}</td>
      <td>${escapeHtml(asset.manufacturer) || '—'}</td>
      <td>${escapeHtml(asset.model) || '—'}</td>
      <td>${twinCell(asset)}</td>
      <td class="text-end text-nowrap">
        <a class="btn btn-sm btn-outline-secondary" href="${dashboardUrl(asset.code)}" title="Dashboard do ativo">
          <i class="bi bi-speedometer2"></i>
        </a>
        <button class="btn btn-sm btn-outline-secondary btn-edit" data-code="${escapeHtml(asset.code)}" title="Editar">
          <i class="bi bi-pencil"></i>
        </button>
        <button class="btn btn-sm btn-outline-danger btn-delete" data-code="${escapeHtml(asset.code)}" title="Excluir">
          <i class="bi bi-trash"></i>
        </button>
      </td>
    </tr>
  `;

  const renderAssets = (assets) => {
    const isEmpty = assets.length === 0;
    if (isEmpty) {
      tableBody.innerHTML =
        '<tr><td colspan="7" class="text-center text-im-muted py-4">Nenhum ativo cadastrado ainda.</td></tr>';
      return;
    }

    tableBody.innerHTML = assets.map(rowHtml).join('');
  };

  const loadAssets = async () => {
    try {
      const assets = await Api.listAssets();
      renderAssets(assets);
    } catch (err) {
      showAlert(alertBox, friendlyErrorMessage(err));
      tableBody.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">Falha ao carregar.</td></tr>';
    }
  };

  const openCreateModal = (prefillCode = '') => {
    editingCode = null;
    resetForm();
    codeField.value = prefillCode;
    modalTitle.textContent = 'Novo ativo';
    assetModal.show();
  };

  const openEditModal = async (code) => {
    try {
      const asset = await Api.getAsset(code);
      editingCode = code;
      fillForm(asset);
      codeField.disabled = true;
      modalTitle.textContent = `Editar ${code}`;
      assetModal.show();
    } catch (err) {
      showAlert(alertBox, friendlyErrorMessage(err));
    }
  };

  const submitForm = async (event) => {
    event.preventDefault();
    clearAlert(alertBox);

    const data = readForm();
    const isEditing = Boolean(editingCode);

    try {
      const request = isEditing ? Api.updateAsset(editingCode, data) : Api.createAsset(data);
      await request;
      assetModal.hide();
      await loadAssets();
    } catch (err) {
      showAlert(alertBox, friendlyErrorMessage(err));
    }
  };

  const requestDelete = (code) => {
    pendingDeleteCode = code;
    deleteAssetCodeEl.textContent = code;
    deleteModal.show();
  };

  const confirmDelete = async () => {
    const hasTarget = Boolean(pendingDeleteCode);
    if (!hasTarget) return;

    try {
      await Api.deleteAsset(pendingDeleteCode);
      deleteModal.hide();
      await loadAssets();
    } catch (err) {
      deleteModal.hide();
      showAlert(alertBox, friendlyErrorMessage(err));
    } finally {
      pendingDeleteCode = null;
    }
  };

  // Vindo da leitura de placa (?new=CODE): abre o cadastro já com o código lido.
  const openRequestedCreate = () => {
    const requestedCode = new URLSearchParams(location.search).get('new');
    const hasRequest = Boolean(requestedCode);
    if (hasRequest) openCreateModal(requestedCode);
  };

  // Delegação de eventos nos botões de cada linha (a tabela é re-renderizada a cada load).
  tableBody.addEventListener('click', (event) => {
    const editBtn = event.target.closest('.btn-edit');
    const deleteBtn = event.target.closest('.btn-delete');

    if (editBtn) openEditModal(editBtn.dataset.code);
    if (deleteBtn) requestDelete(deleteBtn.dataset.code);
  });

  document.getElementById('btnNewAsset').addEventListener('click', () => openCreateModal());
  form.addEventListener('submit', submitForm);
  btnConfirmDelete.addEventListener('click', confirmDelete);

  loadAssets();
  openRequestedCreate();
})();
