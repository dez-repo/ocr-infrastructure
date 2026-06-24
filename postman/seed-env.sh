#!/usr/bin/env bash
#
# Gera o Postman environment local com o imageBase64 preenchido a partir de
# uma imagem de placa. Sem argumento, usa a placa de referência M-01 da
# sprint-challenge.
#
#   ./seed-env.sh [caminho/para/imagem.png]
#
# Saída: Intelligent-Machine.postman_environment.json (ao lado deste script).

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
default_img="/Users/filipe/sprint-challenge-2-2026/placas/originais/M-01.png"
img="${1:-$default_img}"
out="$here/Intelligent-Machine.postman_environment.json"
example="$here/Intelligent-Machine.postman_environment.example.json"

is_missing="false"
[ -f "$img" ] || is_missing="true"
if [ "$is_missing" = "true" ]; then
  echo "Imagem não encontrada: $img" >&2
  exit 1
fi

b64="$(base64 < "$img" | tr -d '\n')"

# Injeta o base64 no campo imageBase64 do environment de exemplo.
jq --arg b64 "$b64" '
  (.values[] | select(.key == "imageBase64") | .value) |= $b64
' "$example" > "$out"

echo "OK -> $out"
echo "imagem: $img  ($(printf %s "$b64" | wc -c | tr -d ' ') chars base64)"
echo "Importe esse arquivo como Environment no Postman."
