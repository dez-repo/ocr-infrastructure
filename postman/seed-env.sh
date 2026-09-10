#!/usr/bin/env bash
#
# Gera o Postman environment local com o imageBase64 preenchido a partir de
# uma imagem de placa e com as credenciais de login do .env da raiz (se
# existir). Sem argumento, usa a placa de exemplo versionada (samples/).
#
#   ./seed-env.sh [caminho/para/imagem.png]
#
# Saída: Intelligent-Machine.postman_environment.json (ao lado deste script,
# fora do git — contém o base64 da imagem e a senha local).

set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
img="${1:-$here/samples/placa-M-01.png}"
out="$here/Intelligent-Machine.postman_environment.json"
example="$here/Intelligent-Machine.postman_environment.example.json"
env_file="$here/../.env"

[ -f "$img" ] || { echo "Imagem não encontrada: $img" >&2; exit 1; }

b64="$(base64 < "$img" | tr -d '\n')"

read_env() {
  [ -f "$env_file" ] || return 0
  grep -E "^$1=" "$env_file" | tail -n 1 | cut -d= -f2-
}

username="$(read_env AUTH_USERNAME)"
password="$(read_env AUTH_PASSWORD)"

# Injeta imagem e credenciais no environment de exemplo; valores vazios mantêm o padrão.
jq --arg b64 "$b64" --arg user "$username" --arg pass "$password" '
  (.values[] | select(.key == "imageBase64") | .value) |= $b64
  | (.values[] | select(.key == "username" and $user != "") | .value) |= $user
  | (.values[] | select(.key == "password" and $pass != "") | .value) |= $pass
' "$example" > "$out"

echo "OK -> $out"
echo "imagem: $img  ($(printf %s "$b64" | wc -c | tr -d ' ') chars base64)"
echo "Importe esse arquivo como Environment no Postman e rode Auth → Login primeiro."
