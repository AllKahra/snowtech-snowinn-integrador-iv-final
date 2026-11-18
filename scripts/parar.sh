#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/scripts/ambiente.sh"
printf 'Projeto a parar: %s (apenas containers desta copia).\n' "$project"
"${COMPOSE[@]}" down
echo '[OK] Containers desta reproducao parados; volumes preservados. Nunca use down -v no original.'
