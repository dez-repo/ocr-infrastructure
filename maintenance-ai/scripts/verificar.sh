#!/usr/bin/env bash
# Cria um ambiente isolado, instala as versoes fixadas e roda a verificacao
# de todos os numeros da documentacao. Uso: bash scripts/verificar.sh [--visao]
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
if [ ! -d .venv ]; then
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
python verificar.py --visao "$@"
