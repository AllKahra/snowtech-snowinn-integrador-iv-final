#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
while true; do
 cat <<'EOF'

============================================================
 SNOWTECH + SNOWINN | ASSISTENTE DA ENTREGA FINAL
============================================================
 1) PUBLICAR no GitHub novo (nao inicia Docker)
 2) Configurar .env guiado e opcionalmente instalar (VM limpa)
 3) Validar a instalacao (sem alterar dados)
 4) Iniciar os containers desta reproducao (VM limpa)
 5) Parar somente esta reproducao (preserva volumes)
 6) Exibir status e enderecos sem revelar senhas
 7) Verificar / instalar requisitos basicos (com sua confirmacao)
 8) Como usar e onde encontrar a documentacao
 0) Sair
EOF
 read -r -p 'Escolha: ' option || exit 0
 case "$option" in
  1) "$ROOT/scripts/publicar-github.sh";;
  2) "$ROOT/setup.sh";;
  3) "$ROOT/verify.sh";;
  4) "$ROOT/start.sh";;
  5) "$ROOT/stop.sh";;
  6)
    echo 'Pasta de codigo:' "$ROOT"
    if [ -f .env ]; then
      echo '[OK] .env privado configurado (senhas ocultas).'
      for key in COMPOSE_PROJECT_NAME APP_PORT PROMETHEUS_PORT LOKI_PORT ALERTMANAGER_PORT GRAFANA_PORT SNOWINN_ADMIN_EMAIL SNOWTECH_CLIENT_EMAIL; do
        v="$(sed -n "s/^${key}=//p" .env | tail -1)"
        [ -z "$v" ] || printf '  %s: %s\n' "$key" "$v"
      done
    else
      echo '[INFO] .env ainda nao foi criado. Isso e normal antes de reproduzir.'
    fi
    if [ -d .git ]; then
      echo 'Git:'; git status -sb || true
      echo 'Remoto:'; git remote -v || true
    else
      echo 'Git ainda nao foi iniciado nesta copia; use a opcao 1.'
    fi;;
  7) "$ROOT/scripts/pre-requisitos.sh";;
  8) printf 'LEIA NESTA ORDEM: README.md > COMECE_AQUI.md > docs/03-INSTALACAO.md > docs/07-PUBLICACAO_GITHUB.md\n';;
  0) echo 'Saindo sem alterar mais nada.';exit 0;;
  *) echo 'Opcao desconhecida.';;
 esac
 done
