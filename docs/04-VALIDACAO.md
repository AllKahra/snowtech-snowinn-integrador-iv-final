# 04 — Validação passo a passo

**Nunca declare resultado aprovado apenas porque um container aparece como `Up`.** Primeiro confira serviços, depois as funções do sistema.

## 1. Verificação automática

No diretório do repositório novo, após `./setup.sh` e início dos containers:

```bash
./verify.sh
```

O script verifica: sintaxe do Compose, dez containers principais, API e banco, acesso às duas interfaces, Grafana, consulta SQL `SELECT 1`, Prometheus, Loki e Alertmanager. Cada teste mostra `[OK]` ou `[FALHA]`; o resumo inclui contagem. Use o retorno da execução para identificar erros; não altere manualmente uma print para parecer aprovada.

Para salvar a execução em arquivo local não rastreado:

```bash
./scripts/coletar-verificacao.sh
```

Os registros ficam em `evidencias/privadas/` (fora do Git). Antes de publicá-los, revise IPs, nomes de usuário, senhas, conteúdo e horários.

## 2. Validação dos componentes pelo navegador

1. **SNOWTECH:** página abre, registro/login de teste funciona, saldo e histórico são consultáveis.
2. **SNOWINN:** login do colaborador funciona e as áreas Visão geral, Operações, Segurança, Incidentes, Riscos, Governança, Grafana, Saúde das fontes e Configurações aparecem.
3. **Prometheus Targets:** `http://localhost:PORTA_PROMETHEUS/targets`; conferir os seis targets `snowtech-api`, `prometheus`, `node-exporter`, `cadvisor`, `loki` e `alertmanager`. Quando houver DOWN, anotar qual é e investigar.
4. **Grafana:** verificar se as fontes Prometheus, Loki e PostgreSQL respondem nas consultas; login administrativo usa a senha escolhida no assistente; Viewer anônimo é apenas mecanismo de laboratório.
5. **Loki:** verificar logs da API e Nginx no período recém-executado; não presumir presença de logs de 11/11/2026 numa base nova.
6. **Alertas:** consultar as regras, inclusive `SnowtechApiDown`, `SnowtechHighLatency` e `SnowtechHigh5xx`. Só declarar FIRING após registrar o evento real.

## 3. Teste de persistência de pagamento simulado

A SNOWTECH precisa de dois usuários distintos para um pagamento com destinatário. Use o cliente criado pelo assistente e cadastre outro usuário fictício pela interface, ou cadastre os dois pela interface. Faça uma transferência simulada de valor pequeno, confira saldo/histórico e consulte a SNOWINN. **Nenhum dinheiro real é movimentado.**

## 4. Checagem de segurança

Confirme que `.env` **não** está no Git:

```bash
git check-ignore .env
```

Se retornar `.env`, ele está ignorado. Se nada aparecer, **não publique** antes de rever `.gitignore`.

## 5. Como documentar a execução

Inclua em sua evidência: horário da execução, versão do commit (`git rev-parse --short HEAD`), porta selecionada (não segredos), resultado de `./verify.sh`, telas relevantes e problemas encontrados. Para ver estado Docker sem mostrar segredos, use o assistente → opção 6, ou `docker compose -p NOME -f docker-compose.yml ps -a`.

**Aprovação:** somente após o teste em uma VM limpa e a conferência dos itens funcionais. A validação de sintaxe não substitui execução ponta a ponta.
