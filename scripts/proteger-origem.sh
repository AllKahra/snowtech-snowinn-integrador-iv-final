#!/usr/bin/env bash
# Nao iniciar uma instalacao nova em cima da VM ativa com os dados historicos.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/scripts/ambiente.sh"
# Se os containers anteriores estiverem na mesma VM, pedir uma VM separada.
if "${DOCKER[@]}" ps --format '{{.Names}}' | grep -Eq '^snowtech-facul-'; then
  echo '[PROTECAO] Encontrei containers da instalacao de faculdade nesta VM.' >&2
  echo 'Para nao misturar os logs e metricas do host, reproduza em outra VM.' >&2
  echo 'O GitHub pode ser publicado nesta VM sem executar Docker.' >&2
  echo 'NENHUM container foi alterado. Nao use docker compose down -v.' >&2
  exit 1
fi
