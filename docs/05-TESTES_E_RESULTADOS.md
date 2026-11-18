# 05 — Reprodução do sistema versus reprodução dos resultados históricos

Existem duas perguntas distintas:

1. **O sistema funciona em uma instalação limpa?** Isso é validado por `./verify.sh`, interfaces, logs e operações simuladas.
2. **O sistema mostra exatamente os quatro incidentes e indicadores do relatório?** Não automaticamente. Os registros `INC-001` a `INC-004`, seus horários UTC e as médias históricas residem no banco usado durante a Sprint 3, **não no ZIP de código**.

## O que se espera de um ambiente novo

O Compose executa `migrate` e `seed`. Com `SEED_GOVERNANCE_DEMO=true`, o seed cria um colaborador, um incidente de demonstração aberto e um risco estrutural, caso ainda não existam. **Esse incidente de exemplo não corresponde ao conjunto final de quatro incidentes encerrados.** Não apresente esses dados iniciais como resultado da Sprint 3.

## Como demonstrar os controles sem falsificar evidências

| Cenário | Onde verificar | Cuidados |
|---|---|---|
| Disponibilidade | Prometheus Targets e health API | Registre horário e janela |
| Autenticação inválida | SNOWTECH, eventos de segurança e logs | Use contas fictícias |
| Limitação HTTP 429 | Logs e eventos de segurança | Só execute no laboratório autorizado, sem afetar terceiros |
| Latência elevada | Prometheus, Grafana, regras de alertas | Teste controlado, retorno à normalidade |
| API indisponível | Alvo `snowtech-api`, regra `SnowtechApiDown` | Não desligue Prometheus; recupere a API ao final |
| Gestão de riscos | Matriz dinâmica e cadastro R-001 | Diferencie score operacional de risco formal |
| Casebook | Rotas internas e PostgreSQL | Registre ocorrência, detecção e recuperação conforme observados |

Não tente preencher automaticamente os tempos históricos com valores fictícios. Os números documentados (MTTD médio 26,34 s e MTTR médio 84,62 s) são **resultados históricos do laboratório**, não uma previsão para instalações novas.

### Referência histórica

No relatório fornecido, há quatro incidentes encerrados: INC-001 (latência), INC-002 (autenticação), INC-003 (abuso de API) e INC-004 (indisponibilidade). Esses resultados devem aparecer na documentação da Sprint 3 com suas evidências originais, não serem tratados como dados recém-gerados após `docker compose up`.

O código da pasta `frontend-snowinn/` inclui `sprint3-governance.json`, utilizado pela visualização histórica da interface. Esse JSON é um **snapshot de referência**, e não substitui o banco PostgreSQL atual.
