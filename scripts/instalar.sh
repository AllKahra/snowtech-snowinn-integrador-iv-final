#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if ! command -v python3 >/dev/null 2>&1; then echo '[ERRO] Instale python3 (veja o guia de prerequisitos).' >&2;exit 1;fi
python3 "$ROOT/scripts/configurar.py"
[ -f .env ] || { echo '[INFO] Configuracao cancelada; nao ha .env. Nada sera iniciado.'; exit 0; }
if grep -q 'CHANGE_ME' .env; then echo '[BLOQUEADO] .env com placeholders CHANGE_ME; defina credenciais locais antes de iniciar.' >&2; exit 1; fi
cat <<'EOF'

A configuracao LOCAL existe. O proximo passo seria iniciar Docker.
Em uma VM com dados historicos da SNOWINN, NAO inicie esta copia.
Publicar no GitHub nao exige iniciar containers.
EOF
read -r -p 'Deseja validar requisitos e INICIAR a nova instalacao nesta maquina? (s/N): ' confirm || exit 0
[[ "${confirm,,}" == s || "${confirm,,}" == sim ]] || { echo '[OK] Apenas configuracao local, sem iniciar Docker.'; exit 0; }
source "$ROOT/scripts/ambiente.sh"
"$ROOT/scripts/proteger-origem.sh"
"${COMPOSE[@]}" config --quiet
printf '[OK] Compose valido; iniciando nova instalacao isolada %s.\n' "$project"
"${COMPOSE[@]}" up --build -d
"${COMPOSE[@]}" ps -a
printf '\n[PRONTO] Execute ./verify.sh para validar; verifique falhas antes de tirar prints.\n'
