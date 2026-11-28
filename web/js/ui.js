'use strict';

// Utilidades de UI compartilhadas entre as páginas: alertas, badges (hash maps,
// sem condicionais encadeadas), geolocalização e conversões.

const showAlert = (containerEl, message, variant = 'danger') => {
  containerEl.innerHTML = `
    <div class="alert alert-${variant} alert-dismissible fade show" role="alert">
      ${message}
      <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    </div>
  `;
};

const clearAlert = (containerEl) => {
  containerEl.innerHTML = '';
};

const escapeHtml = (value) =>
  String(value ?? '').replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[ch]));

// status do job -> { label, className }
const JOB_STATUS_BADGES = {
  completed: { label: 'Concluído', className: 'badge-im-completed' },
  pending: { label: 'Pendente', className: 'badge-im-pending' },
};

const statusBadge = (status) => {
  const badge = JOB_STATUS_BADGES[status] || { label: status || 'Desconhecido', className: 'badge-im-error' };
  return `<span class="badge ${badge.className}">${badge.label}</span>`;
};

// Nível da telemetria do gêmeo digital (mesmos limites do fluxo Node-RED do Forzy).
const LEVEL_BADGES = {
  normal: { label: 'Normal', className: 'badge-im-completed' },
  atencao: { label: 'Atenção', className: 'badge-im-pending' },
  alarme: { label: 'Alarme', className: 'badge-im-error' },
};

const levelBadge = (level) => {
  const badge = LEVEL_BADGES[level] || { label: '—', className: 'text-bg-light border' };
  return `<span class="badge ${badge.className}">${badge.label}</span>`;
};

// Como o ativo de uma leitura foi identificado.
const IDENTIFICATION_BADGES = {
  ocr: { label: 'Pela placa', className: 'badge-twin', icon: 'bi-magic' },
  manual: { label: 'Operador', className: 'text-bg-light border', icon: 'bi-hand-index' },
  none: { label: 'Não identificado', className: 'badge-im-pending', icon: 'bi-question-circle' },
};

const identificationBadge = (identifiedBy) => {
  const badge = IDENTIFICATION_BADGES[identifiedBy] || IDENTIFICATION_BADGES.manual;
  return `<span class="badge ${badge.className}"><i class="bi ${badge.icon}"></i> ${badge.label}</span>`;
};

// HTTP status -> mensagem amigável. Cobre os casos que o gateway realmente emite.
const HTTP_ERROR_MESSAGES = {
  400: 'Dados inválidos. Confira os campos e tente novamente.',
  401: 'Sessão expirada. Entre novamente.',
  404: 'Não encontrado.',
  409: 'Já existe um registro com esse código.',
  424: 'Um serviço dependente não respondeu. Tente novamente em instantes.',
  503: 'Serviço indisponível no momento (verifique se o backend e o R2 estão no ar).',
};

const friendlyErrorMessage = (err) => {
  const known = HTTP_ERROR_MESSAGES[err.status];
  return known || err.message || 'Ocorreu um erro inesperado.';
};

const fileToBase64 = (file) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1]);
    reader.onerror = () => reject(new Error('Não foi possível ler o arquivo de imagem.'));
    reader.readAsDataURL(file);
  });

const formatDate = (isoString) => {
  const hasValue = Boolean(isoString);
  if (!hasValue) return '—';

  return new Date(isoString).toLocaleString('pt-BR');
};

// Remove chaves sem valor antes de enviar à API.
const compact = (object) =>
  Object.fromEntries(Object.entries(object).filter(([, value]) => value !== undefined && value !== null && value !== ''));

const hasLocation = (location) =>
  Boolean(location) && Number.isFinite(location.latitude) && Number.isFinite(location.longitude);

const mapUrl = (location) =>
  `https://www.openstreetmap.org/?mlat=${location.latitude}&mlon=${location.longitude}#map=18/${location.latitude}/${location.longitude}`;

const formatLocation = (location) => {
  const hasAccuracy = Number.isFinite(location.accuracy);
  const accuracy = hasAccuracy ? ` (±${Math.round(location.accuracy)} m)` : '';
  return `${location.latitude.toFixed(5)}, ${location.longitude.toFixed(5)}${accuracy}`;
};

const locationCell = (location) => {
  const isKnown = hasLocation(location);
  if (!isKnown) return '<span class="text-im-muted">—</span>';

  return `<a href="${mapUrl(location)}" target="_blank" rel="noopener" title="${formatLocation(location)}"><i class="bi bi-geo-alt-fill"></i> mapa</a>`;
};

const fieldsSummary = (fields, limit = 3) => {
  const entries = Object.entries(fields || {}).filter(([, value]) => value);
  const hasFields = entries.length > 0;
  if (!hasFields) return '—';

  return entries
    .slice(0, limit)
    .map(([key, value]) => `${escapeHtml(key)}: ${escapeHtml(value)}`)
    .join(' · ');
};

const fieldsTable = (fields) => {
  const entries = Object.entries(fields || {}).filter(([, value]) => value !== null && value !== undefined);
  const hasFields = entries.length > 0;
  if (!hasFields) return '<p class="text-im-muted mb-0">Nenhum campo foi extraído da placa.</p>';

  const rows = entries
    .map(([key, value]) => `<tr><td class="field-key">${escapeHtml(key)}</td><td>${escapeHtml(value)}</td></tr>`)
    .join('');

  return `<table class="table table-sm mb-0"><tbody>${rows}</tbody></table>`;
};

const imagesPair = (images) => {
  const hasImages = Boolean(images);
  if (!hasImages) return '';

  return `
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
  `;
};

const dashboardUrl = (code) => `dashboard.html?code=${encodeURIComponent(code)}`;
