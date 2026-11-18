#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
[ -f .env ] || { echo '[ERRO] .env ausente. Execute ./setup.sh antes.' >&2; exit 1; }
source "$ROOT/scripts/ambiente.sh" || exit 1
get_setting(){ sed -n "s/^$1=//p" .env | tail -1; }
app="$(get_setting APP_PORT)"; app="${app:-28080}"
prom="$(get_setting PROMETHEUS_PORT)"; prom="${prom:-29090}"
loki="$(get_setting LOKI_PORT)"; loki="${loki:-23100}"
alerts="$(get_setting ALERTMANAGER_PORT)"; alerts="${alerts:-29093}"
PASS=0; FAIL=0
ok(){ echo "[OK] $1"; PASS=$((PASS+1)); }
no(){ echo "[FALHA] $1"; FAIL=$((FAIL+1)); }
http_check(){
  local label="$1" addr="$2" expected="${3:-200}" code
  code="$(curl -sS -o /dev/null --max-time 10 -w '%{http_code}' "$addr" 2>/dev/null || true)"
  if [ "$code" = "$expected" ]; then ok "$label HTTP $code"; else no "$label HTTP ${code:-sem resposta} (esperado $expected)"; fi
}
command -v curl >/dev/null || { echo '[ERRO] curl ausente.'; exit 1; }
echo '================================================================'
echo ' SNOWTECH / SNOWINN | VALIDACAO DA INSTALACAO ATUAL'
echo '================================================================'
echo "Projeto Docker: $project"
echo "Entrada web: http://localhost:$app/"
if "${COMPOSE[@]}" config --quiet >/dev/null 2>&1; then ok 'Configuracao Docker Compose'; else no 'Configuracao Docker Compose'; fi
running="$("${COMPOSE[@]}" ps --status running --services 2>/dev/null || true)"
for svc in postgres api nginx prometheus node-exporter cadvisor loki alloy alertmanager grafana; do
  if printf '%s\n' "$running" | grep -qx "$svc"; then ok "Container $svc em execucao"; else no "Container $svc em execucao"; fi
done
body="$(curl -fsS --max-time 10 "http://127.0.0.1:${app}/api/health" 2>/dev/null || true)"
if printf '%s' "$body" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d.get("status")=="ok" and d.get("database")=="connected"' 2>/dev/null; then
  ok 'API saudavel e banco conectado'
else
  no 'API saudavel e banco conectado'
fi
http_check 'SNOWTECH' "http://127.0.0.1:${app}/"
http_check 'SNOWINN' "http://127.0.0.1:${app}/snowinn/"
http_check 'Grafana API' "http://127.0.0.1:${app}/grafana/api/health"
db="$("${COMPOSE[@]}" exec -T postgres sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT 1;"' 2>/dev/null || true)"
if [ "$db" = 1 ]; then ok 'PostgreSQL SELECT 1'; else no 'PostgreSQL SELECT 1'; fi
http_check 'Prometheus ready' "http://127.0.0.1:${prom}/-/ready"
http_check 'Loki ready' "http://127.0.0.1:${loki}/ready"
http_check 'Alertmanager ready' "http://127.0.0.1:${alerts}/-/ready"
echo '----------------------------------------------------------------'
printf 'RESULTADO: %s OK | %s FALHAS\n' "$PASS" "$FAIL"
if [ "$FAIL" -eq 0 ]; then
 echo 'STATUS: VERIFICACOES SEM FALHAS (nao substitui teste completo da interface)'
 exit 0
fi
echo 'STATUS: FALHAS ENCONTRADAS - consulte docs/08-PROBLEMAS_COMUNS.md'
exit 1
