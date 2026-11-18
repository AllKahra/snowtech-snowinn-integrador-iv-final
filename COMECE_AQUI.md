# COMECE AQUI — o roteiro mais simples

Este manual é para quem **nunca instalou ou publicou** o SNOWTECH/SNOWINN.

## Você está em qual situação?

### A — Já criou um GitHub novo e quer publicar ANTES de testar (recomendado neste momento)

1. Extraia o ZIP final numa pasta NOVA do Kali, sem substituir `SNOWINN_TESTE_FACULDADE`.
2. Abra o terminal **na pasta que contém `README.md` e `assistente.sh`**.
3. Execute `pwd` e `ls -la` para confirmar a pasta.
4. Execute `./assistente.sh`.
5. Selecione **1 — PUBLICAR no GitHub novo**.
6. O assistente pede o nome/e-mail do autor do commit, caso o Git ainda não os tenha, e a **URL do NOVO repositório**. Ele não pede senhas do GitHub.
7. Revise o resumo dos arquivos preparado para o commit.
8. Confirme o commit e o push apenas se a URL estiver correta. Se o GitHub tiver criado um README inicial, pode ser necessário reconciliar o histórico; **nunca use `git push --force`**.
9. Abra o repositório no navegador e confira README, pastas, documentação e ausência de `.env`.

**Este caminho não usa Docker nem altera sua instalação antiga.** Consulte [publicação detalhada](docs/07-PUBLICACAO_GITHUB.md).

### B — Você quer INSTALAR essa edição numa VM nova para provar que é reproduzível

1. Utilize **outra VM Kali/Debian/Ubuntu**, não a VM onde estão funcionando os containers `snowtech-facul-*`.
2. Confirme Git, Python 3, Docker Engine, Compose v2, curl e OpenSSL. O menu `./assistente.sh` → **7** ajuda a identificar faltantes.
3. Dentro do clone do repositório final, execute `./assistente.sh` → **2**.
4. O assistente pergunta: **nome isolado da instalação, portas, nome do banco, usuário e senha do banco, usuário e senha do Grafana, e-mail e senha do colaborador SNOWINN, criação opcional de um cliente SNOWTECH e dados de demonstração**.
5. Escolha **1 — gerar senha forte** sempre que não tiver motivo específico para definir uma senha manual. A tela nunca mostra a senha.
6. Confira o resumo e autorize a gravação do `.env`. Ele é armazenado apenas nessa VM com permissão restrita e ignorado pelo Git.
7. Quando o instalador perguntar se deve **iniciar Docker**, confirme apenas numa VM isolada e preparada. Na VM original escolha **não**.
8. Quando iniciar, rode `./verify.sh` e confira o resumo de resultados. Se houver falha, consulte `docs/08-PROBLEMAS_COMUNS.md`.
9. Acesse SNOWTECH (`/`), SNOWINN (`/snowinn/`) e Prometheus (`/targets`) nas portas escolhidas.
10. Teste login de colaborador e cliente, pagamento simulado, histórico e consultas. Registre as capturas em `evidencias/privadas/` (não rastreadas).

**Você NÃO precisa criar e-mails reais.** `analista@snowinn.local` e `cliente@snowtech.local` são exemplos de identificadores que funcionam somente como logins locais na aplicação. O programa não envia e-mails e não registra domínios externos.

## Entenda os comandos sem decorar

| Comando | O que faz | Apaga dados? |
|---|---|---|
| `./assistente.sh` | Mostra opções guiadas | Não |
| `./setup.sh` | Configura e oferece iniciar a edição nova | Não sobrescreve `.env` existente |
| `./start.sh` | Sobe apenas a instalação de reprodução | Não |
| `./verify.sh` | Faz checagens de leitura | Não |
| `./stop.sh` | Para os containers de reprodução | **Não exclui volumes** |
| `docker compose down -v` | **NÃO EXECUTE** | Pode excluir os volumes persistidos |

## E se o projeto original estiver rodando na mesma VM?

**Pode publicar no GitHub normalmente.** Os comandos do Git são independentes do Docker. Já os scripts de inicialização desta edição **bloqueiam** o início quando detectam `snowtech-facul-*`, porque ferramentas como cAdvisor e Alloy podem observar outros containers do host e misturar as métricas do laboratório.

## O que significa “reproduzir o projeto”?

**Reproduzir o sistema:** subir os serviços, abrir os sites, cadastrar/acessar contas, gerar logs e métricas e validar tudo isso. **Reproduzir exatamente o passado:** exigiria as mesmas janelas, eventos e dados históricos, que não são copiados para uma instalação nova. Os quatro incidentes encerrados do relatório pertencem à instalação anterior, não surgem automaticamente no banco novo.

Se alguma opção falhar, copie o **erro técnico, sem senhas** e consulte `docs/08-PROBLEMAS_COMUNS.md`.
