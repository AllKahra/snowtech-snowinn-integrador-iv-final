# 01 — Mapa das pastas para iniciantes

**Regra de ouro:** entre na pasta que contém `README.md`, `assistente.sh` e `docker-compose.yml` antes de executar comandos.

| Pasta ou arquivo | O que contém | Quando consultar |
|---|---|---|
| `backend/` | API FastAPI, autenticação, pagamentos, eventos, análise de métricas e Casebook | Para estudar as regras de negócio e segurança |
| `frontend-snowtech/` | Página do cliente financeiro | Para ver o que o usuário comum acessa |
| `frontend-snowinn/` | Interface interna do colaborador | Para ver visão geral, operações, incidentes, risco e governança |
| `database/init/` | SQL que cria as tabelas da base vazia | Na explicação de persistência |
| `database/migrations/` | Estruturas adicionais de governança e usuário de leitura | Para entender incidentes, riscos e princípio de menor privilégio |
| `nginx/` | Proxy: `/`, `/snowinn/`, `/api/`, `/grafana/` | Para explicar de onde vem cada interface |
| `monitoring/prometheus/` | Scrapes e regras de alerta | Para estudar métricas, alvos e alertas |
| `monitoring/alloy/` | Leitura dos logs Docker | Para entender a chegada de logs ao Loki |
| `monitoring/loki/` | Configuração da ferramenta de logs | Para investigação |
| `monitoring/alertmanager/` | Recebimento de alertas | Para resposta a incidentes |
| `grafana/` | Fontes de dados e dashboards | Para gráficos e consultas |
| `evidencias/publicadas/` | Registros revisados da instalação anterior, marcados como históricos | Ao citar evidências do relatório |
| `evidencias/privadas/` | Capturas geradas em testes locais; fica fora do Git | Durante testes novos |
| `docs/` | Todos os manuais | Sempre que houver dúvidas |
| `docs/referencias/` | Uma cópia do Compose da **origem**, somente para comparação | Não iniciar esses containers |
| `scripts/` | Assistentes de configuração, publicação, inicialização e verificação | Para automatizar tarefas com segurança |
| `.env.example` | Exemplo SEM senha real | Para saber quais parâmetros o sistema usa |
| `.env` | Segredos criados localmente pelo assistente | **Nunca publicar** nem mostrar em prints |
| `docker-compose.yml` | **Único Compose destinado à execução nova** | Instalação reproduzível |

Nesta edição, versões experimentais `.snowinn-ui-v2`, backups `.bak`, Compose antigo da raiz, bases reais e volumes não fazem parte da instalação. **Isso foi intencional**: o site efetivamente servido no laboratório é `frontend-snowinn/index.html`, que foi preservado.
