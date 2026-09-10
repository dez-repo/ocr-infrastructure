#!/bin/sh
# Gera config.js a partir do template usando API_BASE_URL do ambiente,
# então segue para o comando original (nginx).
set -e

sed "s#\${API_BASE_URL}#${API_BASE_URL}#g" \
  /usr/share/nginx/html/config.js.template \
  > /usr/share/nginx/html/config.js

exec "$@"
