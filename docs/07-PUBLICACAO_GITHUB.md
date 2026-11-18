# 07 — Publicar em um NOVO repositório GitHub, sem mexer no antigo

Esta é a etapa que pode ser feita **agora**, no próprio Kali que já possui a SNOWINN funcionando. **Não é necessário iniciar ou desligar Docker para publicar.**

## 1. Preparar o NOVO repositório no site GitHub

Você precisa ter uma conta GitHub com acesso ao novo repositório criado por você. No GitHub, se ainda não criou: **New repository**, escolha um nome novo, preferência **Private** durante revisão, e não marque README, `.gitignore` ou licença. O projeto já possui README e `.gitignore`.

**NUNCA use como destino o repositório antigo** `AllKahra/snowinn-snowtech-integrador-iv`. O publicador bloqueia exatamente esse destino.

Se o novo repositório já tem um README/commit inicial, **não tente sobrescrever à força**. Consulte a seção de erros ao final e informe o que a tela mostrar para preservar o histórico existente.

## 2. Confirmar a pasta NOVA (não o projeto de faculdade)

No Kali, entre na pasta extraída que contém `assistente.sh`, `README.md` e `MANIFESTO_DA_EDICAO.md`.

```bash
pwd
ls -la
```

Se estiver em `SNOWINN_TESTE_FACULDADE` ou numa pasta com o código antigo sem os guias novos, **PARE** e volte à pasta da edição final. O script impede publicação numa pasta sem o manifesto esperado.

## 3. Executar assistente de publicação

```bash
./assistente.sh
```

Escolha **1 — PUBLICAR no GitHub novo**.

O assistente explicará as etapas, sem pedir senha do GitHub:

1. Verifica marcadores da edição final e confirma se você quer preparar Git **nesta pasta apenas**.
2. Se ainda não houver `.git`, executa `git init -b main` **apenas aqui**.
3. Se o Git não tiver nome/e-mail de autoria definidos, pede os dois. Para privacidade, você pode usar o e-mail `noreply` fornecido nas configurações do seu GitHub; isso é diferente do login do colaborador SNOWINN.
4. Pede a URL HTTPS ou SSH do **repositório novo**, por exemplo `https://github.com/SEU_USUARIO/SEU_REPO_NOVO.git`. **Nunca** coloque tokens ou senhas dentro da URL.
5. Confere o destino e bloqueia o endereço do repositório original.
6. Confere se `.env` está ignorado, se há `.git` aninhado, se existem nomes de arquivos sensíveis na preparação e alguns padrões de token/chave em texto.
7. Mostra um resumo da lista de arquivos. Você decide se aprova o commit.
8. Só depois pergunta se pode fazer `git push -u origin main` para o novo repositório.

**A verificação automática não encontra todas as senhas acidentalmente escritas em arquivos.** Revise seu código e suas evidências antes de tornar o repositório público.

## 4. Confirmar publicação pelo navegador

Abra o endereço do **novo** GitHub e confira:

- README na página inicial e link COMECE AQUI;
- pastas backend, frontend-snowinn, frontend-snowtech, database, nginx, monitoring, grafana;
- `docker-compose.yml`, `scripts`, `docs` e `assistente.sh`;
- evidências históricas marcadas como tal;
- **nenhum `.env` real, backup privado, token ou volume de banco**;
- projeto da equipe **anterior** permanece intacto.

## 5. Mensagens de erro comuns

- **`Repository not found` / 404:** confira URL, nome exato, permissão da sua conta e login no GitHub. Repositórios privados podem não estar acessíveis sem autorização.
- **`Authentication failed`:** GitHub pode exigir login pelo navegador, gerenciador de credenciais, token de acesso pessoal ou chave SSH. O script não coleta nem gera token do GitHub; siga o método de autenticação da sua conta. Não envie token em conversa.
- **`rejected (fetch first)` / `non-fast-forward`:** o repositório novo já contém commits. **Não use `--force`.** Compare o histórico antes de decidir rebase ou merge; peça orientação apresentando `git status`, `git log --oneline -3` e `git remote -v` (sem credenciais).
- **`nothing to commit`:** não há mudanças novas; pode ser normal após um commit anterior.
- **`Permission denied`:** confira permissão de escrita no repositório e chave SSH, se aplicável.

## 6. Testar depois, sem mexer no original

Use uma VM diferente para validar reprodução. Isso preserva o ambiente da faculdade e evita contaminação de dados de host monitorados por cAdvisor/Alloy. Siga `COMECE_AQUI.md` → Situação B.

## 7. Publicar relatório e novas prints

O ZIP de código original não incluiu de modo inequívoco a versão final aprovada do relatório. **Não enviamos um rascunho como se fosse final.** Depois de revisá-lo, coloque o PDF em `docs/relatorios/`, coloque prints revisadas em `evidencias/publicadas/`, registre sua origem e faça um novo commit. Consulte `docs/06-EVIDENCIAS.md`.
