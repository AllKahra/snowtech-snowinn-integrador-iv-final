#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
[ -f .env ] || { echo '[ERRO] Execute ./setup.sh primeiro.' >&2; exit 1; }
if grep -q 'CHANGE_ME' .env; then echo '[BLOQUEADO] .env com placeholders CHANGE_ME; defina credenciais locais antes de iniciar.' >&2; exit 1; fi
source "$ROOT/scripts/ambiente.sh"
"$ROOT/scripts/proteger-origem.sh"
"${COMPOSE[@]}" config --quiet
"${COMPOSE[@]}" up -d
"${COMPOSE[@]}" ps -a
