#!/usr/bin/env bash
# Compartilhado pelos scripts de execucao; nenhuma credencial e exibida.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if ! command -v docker >/dev/null 2>&1; then
  echo '[ERRO] Docker nao instalado. Execute ./assistente.sh > Pre-requisitos.' >&2; exit 1
fi
if docker info >/dev/null 2>&1; then
  DOCKER=(docker)
elif command -v sudo >/dev/null 2>&1 && sudo docker info >/dev/null 2>&1; then
  DOCKER=(sudo docker)
else
  echo '[ERRO] Docker inacessivel. Verifique o servico e permissoes (docs/03-INSTALACAO.md).' >&2; exit 1
fi
if ! "${DOCKER[@]}" compose version >/dev/null 2>&1; then
  echo '[ERRO] Docker Compose v2 nao esta disponivel. Veja docs/08-PROBLEMAS_COMUNS.md.' >&2; exit 1
fi
project="snowinn-integrador-final"
if [ -f .env ]; then
  project="$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env | tail -1)"
  [ -n "$project" ] || project="snowinn-integrador-final"
fi
if ! [[ "$project" =~ ^[a-z][a-z0-9_-]{2,45}$ ]]; then
  echo '[ERRO] COMPOSE_PROJECT_NAME invalido no .env.' >&2; exit 1
fi
COMPOSE=("${DOCKER[@]}" compose -p "$project" -f "$ROOT/docker-compose.yml")
