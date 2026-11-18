# Checklist de publicação e reprodução

## Fase A — publicar na conta GitHub nova (sem rodar Docker)

- [ ] Nova pasta extraída e `pwd` conferido (não é o projeto da faculdade)
- [ ] `./assistente.sh` → 1, com URL do **repositório novo**
- [ ] `README.md`, `COMECE_AQUI.md`, docs e scripts aparecem no resumo
- [ ] `.env`, tokens, chaves e backups não aparecem no Git
- [ ] Evidências publicadas revisadas quanto a dados privados
- [ ] Commit e push concluídos **sem `--force`**
- [ ] Novo GitHub mostra a árvore de pastas e o README
- [ ] Antigo GitHub permanece intacto
- [ ] PDF final adicionado apenas quando escolhido e revisado

## Fase B — reproduzir em VM limpa (posteriormente)

- [ ] Docker, Compose v2, Python 3, curl e Git disponíveis
- [ ] `./assistente.sh` → 2, configurou portas e credenciais privadas
- [ ] `.env` existe localmente e não aparece no Git
- [ ] Dez serviços contínuos em execução, duas tarefas one-shot concluídas
- [ ] `./verify.sh` mostra `FALHAS: 0`
- [ ] Prometheus mostra alvos e séries corretas
- [ ] Login de colaborador e cliente fictício funciona
- [ ] Pagamento fictício aparece no histórico
- [ ] Grafana, Loki e alertas são consultáveis
- [ ] Screenshots e horários dos testes foram registrados sem dados privados
- [ ] Uma pessoa que não desenvolveu conseguiu seguir os guias sem auxílio

## Fase C — relatório e comunicação

- [ ] Arquitetura oficial conferida
- [ ] Incidentes históricos identificados corretamente como históricos
- [ ] Tabelas e prints confirmam os valores que o texto afirma
- [ ] PDF final revisado e adicionado em `docs/relatorios/`
- [ ] Riscos remanescentes e limitações declarados
