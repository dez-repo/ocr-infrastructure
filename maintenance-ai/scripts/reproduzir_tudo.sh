#!/usr/bin/env bash
# Reexecuta o pipeline do assistente do zero (base documental, indice,
# avaliacao da recuperacao, reavaliacao dos modelos, contexto dos cenarios)
# e depois confere os numeros. Nao precisa de chave de API: as respostas
# dos cenarios sao as versionadas (modo sessao). Uso: bash scripts/reproduzir_tudo.sh
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] && source .venv/bin/activate
cd sprint4_rag
python gerar_documentacao.py
python indexar.py
python avaliar_recuperacao.py | tail -1
python reavaliar_modelos.py | head -4
python cenarios.py coletar
cd ..
python verificar.py --visao
