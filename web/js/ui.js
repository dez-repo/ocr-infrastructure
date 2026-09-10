'use strict';

// Utilidades de UI compartilhadas entre as páginas: alertas, badge de
// status (hash map, sem condicionais) e conversão de arquivo -> base64.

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

// status do job -> { label, className }
const JOB_STATUS_BADGES = {
  completed: { label: 'Concluído', className: 'badge-im-completed' },
  pending: { label: 'Pendente', className: 'badge-im-pending' },
};

const statusBadge = (status) => {
  const badge = JOB_STATUS_BADGES[status] || { label: status || 'Desconhecido', className: 'badge-im-error' };
  return `<span class="badge ${badge.className}">${badge.label}</span>`;
};

// HTTP status -> mensagem amigável. Cobre os casos que o gateway realmente emite.
const HTTP_ERROR_MESSAGES = {
  400: 'Dados inválidos. Confira os campos e tente novamente.',
  404: 'Não encontrado.',
  409: 'Já existe um registro com esse código.',
  424: 'A leitura OCR falhou ao processar a placa. Tente uma foto mais nítida.',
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

const escapeHtml = (value) =>
  String(value ?? '').replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[ch]));

const formatDate = (isoString) => {
  const hasValue = Boolean(isoString);
  if (!hasValue) return '—';

  return new Date(isoString).toLocaleString('pt-BR');
};
