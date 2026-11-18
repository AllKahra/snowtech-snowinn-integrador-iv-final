# 11 — Roteiro de demonstração para o avaliador

## Etapa 1 — apresentação da arquitetura

Abra o README e explique: SNOWTECH = interface do cliente; SNOWINN = interface interna; Nginx distribui rotas; FastAPI processa operações; PostgreSQL persiste; Prometheus mede; Alloy/Loki centralizam logs; Alertmanager gerencia alertas; Grafana mostra os indicadores. A arquitetura visual oficial está descrita no relatório acadêmico da equipe e deve ser incluída aqui somente depois de conferir o arquivo definitivo.

## Etapa 2 — mostrar que não depende de telas fictícias

1. Inicie uma instalação nova em VM limpa.
2. `./verify.sh`: mostre a contagem de verificações e a ausência de falhas, se realmente ocorrer.
3. `Prometheus /targets`: mostre o estado dos alvos coletados.
4. SNOWTECH: autentique um cliente de teste, faça pagamento simulado e consulte histórico.
5. SNOWINN: confira a atividade financeira e o contexto técnico.

## Etapa 3 — segurança e observabilidade

Mostre a política de perfis JWT/RBAC, eventos de autenticação, rate limiting, indicadores da API, logs no Loki e regras de alerta. **Não provoque ataques ou quedas se o avaliador depender da disponibilidade da mesma instância**. Faça demonstrações controladas somente em instalação autorizada e recupere os serviços depois.

## Etapa 4 — governança e investigação

Explique Casebook, matriz de riscos, registro R-001, KPIs/KRIs e exportações SHA-256. Os dados consolidados da Sprint 3 pertencem à instalação original; se o banco novo exibir apenas registros de demonstração, identifique-os explicitamente.

## Etapa 5 — feche com rastreabilidade

Mostre onde ficam o código, o manual de reprodução, os resultados da verificação, as evidências revisadas e a declaração das limitações em `docs/09-LIMITACOES.md`. Não apresente testes pendentes como concluídos.
