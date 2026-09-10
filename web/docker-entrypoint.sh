#!/bin/sh
# Gera config.js a partir do template com as URLs vistas pelo navegador
# (API_BASE_URL e TWIN_DASHBOARD_URL), então segue para o comando original (nginx).
set -e

sed \
  -e "s#\${API_BASE_URL}#${API_BASE_URL}#g" \
  -e "s#\${TWIN_DASHBOARD_URL}#${TWIN_DASHBOARD_URL}#g" \
  /usr/share/nginx/html/config.js.template \
  > /usr/share/nginx/html/config.js

exec "$@"
