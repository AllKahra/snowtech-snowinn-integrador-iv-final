#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p evidencias/privadas
STAMP="$(date +%Y%m%d-%H%M%S)"
FILE="evidencias/privadas/verificacao-${STAMP}.txt"
echo "Salvando resultado local em $FILE (fora do Git)."
./verify.sh 2>&1 | tee "$FILE"
