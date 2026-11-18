#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo '=== CONFERENCIA DO AMBIENTE ==='
missing=()
for cmd in git python3 openssl curl docker; do
  if command -v "$cmd" >/dev/null 2>&1; then echo "[OK] $cmd"; else echo "[FALTA] $cmd"; missing+=("$cmd"); fi
done
if command -v docker >/dev/null 2>&1; then
  if docker compose version >/dev/null 2>&1; then echo '[OK] Docker Compose v2'; else echo '[FALTA] Docker Compose v2'; fi
fi
if [ "${#missing[@]}" -eq 0 ] && command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  echo '[OK] Dependencias basicas presentes. Isso nao confirma os containers.'
  exit 0
fi
echo
cat <<'EOF'
Para Kali/Debian/Ubuntu, posso instalar apenas as dependencias basicas via apt.
Isso pode alterar pacotes do SISTEMA e exige senha sudo; nao altera o codigo do projeto.
Nao tentarei instalar Docker Compose v2 de um pacote inexistente; verificarei a disponibilidade.
Para apenas publicar no GitHub, voce so precisa de git.
EOF
if ! command -v apt-get >/dev/null 2>&1; then
  echo '[INFO] Nao parece ser Kali/Debian/Ubuntu; veja docs/03-INSTALACAO.md.'; exit 1
fi
read -r -p 'Autoriza executar sudo apt-get install nesta VM? (s/N): ' response || exit 1
[[ "${response,,}" == s || "${response,,}" == sim ]] || { echo 'Nenhum pacote instalado.';exit 0; }
cmd=(git python3 openssl curl docker.io)
# Detecta pacote de Compose disponibilizado pela distribuicao.
compose_pkg=''
for candidate in docker-compose-v2 docker-compose-plugin; do
 if apt-cache show "$candidate" >/dev/null 2>&1; then compose_pkg="$candidate"; break; fi
done
[ -z "$compose_pkg" ] || cmd+=("$compose_pkg")
sudo apt-get update
sudo apt-get install -y "${cmd[@]}"
if command -v systemctl >/dev/null 2>&1; then
  sudo systemctl enable --now docker || true
fi
if ! docker compose version >/dev/null 2>&1; then
  echo '[PENDENTE] Compose v2 ainda nao foi encontrado. Veja docs/03-INSTALACAO.md para a instalacao oficial.'
else
  echo '[OK] Docker Compose v2 detectado.'
fi
echo '[CONCLUIDO] Execute ./assistente.sh > 2 em VM nova para configurar o ambiente.'
