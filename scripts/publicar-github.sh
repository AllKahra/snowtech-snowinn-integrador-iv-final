#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
[ -f README.md ] && [ -f MANIFESTO_DA_EDICAO.md ] && [ -f docker-compose.yml ] || {
 echo '[BLOQUEADO] Esta pasta nao parece ser a EDICAO FINAL do projeto. Nada foi enviado.' >&2; exit 1;
}
command -v git >/dev/null || { echo '[ERRO] Instale Git antes de continuar.'; exit 1; }
read -r -p 'Deseja preparar Git apenas nesta pasta de edicao final? (s/N): ' ready || exit 0
[[ "${ready,,}" == s || "${ready,,}" == sim ]] || { echo 'Cancelado.'; exit 0; }
echo
printf 'Pasta conferida: %s\n' "$ROOT"
if [ ! -d .git ]; then
  git init -b main
else
  echo '[OK] Esta pasta ja possui .git; o historico existente nao sera reinicializado.'
fi
if [ -z "$(git config user.name || true)" ]; then
  read -r -p 'Nome a exibir nos commits Git: ' uname
  [ -n "$uname" ] || { echo '[ERRO] Nome obrigatorio'; exit 1; }
  git config user.name "$uname"
fi
if [ -z "$(git config user.email || true)" ]; then
  read -r -p 'E-mail para autoria Git (pode ser endereco noreply do GitHub): ' uemail
  [ -n "$uemail" ] || { echo '[ERRO] E-mail obrigatorio'; exit 1; }
  git config user.email "$uemail"
fi
printf '\nCole APENAS o endereco HTTPS ou SSH do NOVO repositorio que voce ja criou no GitHub.\n'
read -r -p 'URL NOVA do GitHub: ' url
if [[ "$url" =~ ^https://github\.com/([[:alnum:]_.-]+)/([[:alnum:]_.-]+)(\.git)?$ ]]; then
  repo="${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"
elif [[ "$url" =~ ^git@github\.com:([[:alnum:]_.-]+)/([[:alnum:]_.-]+)(\.git)?$ ]]; then
  repo="${BASH_REMATCH[1]}/${BASH_REMATCH[2]}"
else
  echo '[BLOQUEADO] Informe uma URL valida do GitHub. Nao cole tokens na URL.' >&2; exit 1
fi
# Regex acima pode absorver .git no nome; normalizar antes da comparacao.
repo="${repo%.git}"
if [[ "${repo,,}" == 'allkahra/snowinn-snowtech-integrador-iv' ]]; then
  echo '[BLOQUEADO] Esse e o repositorio ORIGINAL. Informe o novo repositorio.' >&2; exit 1
fi
if git remote get-url origin >/dev/null 2>&1; then
  old="$(git remote get-url origin)"
  if [ "$old" != "$url" ]; then
    echo "[BLOQUEADO] origin atual ja aponta para outro endereco: $old" >&2
    echo 'Nada sera substituido automaticamente. Revise o remoto manualmente.' >&2
    exit 1
  fi
else
  git remote add origin "$url"
fi
echo
printf 'NOVO destino: %s\n' "$url"
read -r -p 'Confirma que este e o repositorio novo, NAO o historico da equipe? (s/N): ' conf
[[ "${conf,,}" == s || "${conf,,}" == sim ]] || { echo 'Cancelado antes do commit.'; exit 0; }
if [ -e .env ]; then
  if ! git check-ignore -q .env; then
    echo '[BLOQUEADO] .env nao esta ignorado pelo Git.' >&2; exit 1
  fi
fi
# Descobrir sub-repositorios inadvertidos antes do git add.
if find . -mindepth 2 -type d -name .git -print -quit | grep -q .; then
 echo '[BLOQUEADO] Ha outro .git dentro da arvore. Revise o conteudo antes de publicar.' >&2; exit 1
fi
git add -A
if git diff --cached --check; then :; else echo '[BLOQUEADO] git diff encontrou espacos/erros.' >&2; exit 1; fi
# Impedir secrets comuns por caminho, mesmo se as regras do ignore forem alteradas.
if git diff --cached --name-only | grep -Ei '(^|/)\.env($|\.)|(^|/)id_rsa($|\.)|\.pem$|\.key$|\.p12$|\.pfx$|(^|/)(backups|volumes)/' | grep -Ev '(^|/)\.env\.example$'; then
 echo '[BLOQUEADO] Arquivo de potencial segredo preparado para commit. Remova-o do stage.' >&2
 exit 1
fi
if git grep -n -I -E '(-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]+)' -- ':!historico/' >/dev/null 2>&1; then
 echo '[BLOQUEADO] Possivel token/chave em arquivo. Revise antes de continuar.' >&2; exit 1
fi
echo
echo '=== RESUMO DA PUBLICACAO ==='
git diff --cached --stat || true
printf '\n[ATENCAO] Revise o codigo, textos, prints e arquivos antes de autorizar o commit.\n'
echo 'Este script nao coleta nem pede senhas do GitHub; autenticacao e pelo fluxo do Git.'
read -r -p 'Criar commit com esses arquivos? (s/N): ' commitok
[[ "${commitok,,}" == s || "${commitok,,}" == sim ]] || { echo 'Arquivos foram preparados no stage, mas nenhum commit/push foi realizado.'; exit 0; }
if ! git diff --cached --quiet; then
  git commit -m 'Entrega final organizada: SNOWTECH SNOWINN Sprint 3'
else
  echo '[INFO] Nenhum arquivo novo para commit.'
fi
branch="$(git branch --show-current)"
if [ -z "$branch" ]; then echo '[ERRO] Nao ha branch ativa.'; exit 1; fi
printf '\nDestino: %s | branch local: %s\n' "$url" "$branch"
echo 'Se o GitHub ja tiver um commit inicial, o push pode ser recusado; NUNCA use --force.'
read -r -p 'Enviar (push) agora para o novo repositorio? (s/N): ' pushok
[[ "${pushok,,}" == s || "${pushok,,}" == sim ]] || { echo 'Commit local criado; push nao realizado.'; exit 0; }
if git push -u origin "$branch"; then
  echo '[OK] GitHub recebeu a branch. Abra o repositorio e confira os arquivos e o README.'
else
  echo '[ATENCAO] Push nao concluido (credencial, permissao ou historico remoto preexistente).' >&2
  echo 'Nao execute force push. Consulte docs/07-PUBLICACAO_GITHUB.md.' >&2
  exit 1
fi
