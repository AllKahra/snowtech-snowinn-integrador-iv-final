# 10 — E-mails, senhas, permissões e proteção do projeto

## Contas existentes no sistema

| Conta | Para que serve | Quem cria | Precisa ser e-mail real? |
|---|---|---|---|
| **Colaborador SNOWINN** | Entrar no painel interno e consultar indicadores | O `seed_demo.py`, com e-mail e senha selecionados no assistente | **Não.** É um identificador de login local |
| **Cliente SNOWTECH** | Entrar no site e fazer operações simuladas | Assistente opcional ou cadastro via site | **Não.** É um identificador de login local |
| **Admin Grafana** | Administrar a ferramenta de monitoramento | O próprio Grafana, usando credenciais do `.env` | **Não.** O usuário padrão pode ser `admin` |
| **PostgreSQL** | Persistência do negócio | Inicialização do banco com usuário e senha locais | Não envolve e-mail |
| **grafana_reader** | Consultas SQL de leitura, sem escrita de transações | Migração SQL, com senha separada | Não envolve e-mail |
| **GitHub** | Publicar código no repositório novo | Você, pela sua conta existente no GitHub | A conta GitHub usa seu próprio método de autenticação |

**Nenhuma dessas contas cria uma caixa de e-mail externa ou envia mensagens**. Para testes acadêmicos, use `.local` e nunca credenciais pessoais reais.

## Onde as senhas ficam

O assistente grava `.env` no diretório principal do **clone local da instalação nova**. O arquivo tem permissão `600` e é ignorado por `.gitignore`. O programa não imprime senhas na tela. Nunca publique `.env`, nem faça prints mostrando seu conteúdo. A amostra `.env.example` tem `CHANGE_ME` e é segura para publicar.

## Esqueci uma senha: o que fazer?

Se gerou uma senha automática, consulte `.env` **apenas na própria VM com um editor de texto**, sem compartilhar o conteúdo. Se o banco foi inicializado, não altere simplesmente `POSTGRES_PASSWORD` no `.env`: a senha interna do PostgreSQL persistida no volume não muda automaticamente. O mesmo raciocínio se aplica ao usuário inicial do Grafana. Antes de trocar credenciais de uma instalação com dados, siga procedimento de alteração específico para o serviço.

Se ainda **não iniciou os containers**, você pode rever os parâmetros em um editor com segurança. Se já iniciou, use um procedimento de rotação de credenciais e faça backup antes, sem apagar volumes.

## Segurança ao publicar

1. Não publique `.env`, `*.key`, `*.pem`, dumps do banco, exportações com tokens, cookies ou capturas contendo credenciais.
2. Não cole senhas ou tokens no terminal durante uma gravação de tela ou chat.
3. `docker compose config` **sem `--quiet` pode revelar senhas**; prefira `docker compose config --quiet` em evidências.
4. Escolha **Private** no GitHub até revisar todos os documentos, capturas e arquivos.
5. Não expor a aplicação na internet. O Compose de reprodução vincula portas externas ao loopback `127.0.0.1`, o Grafana oferece Viewer anônimo apenas em laboratório e cAdvisor acessa recursos sensíveis do host.
6. Não reutilize credenciais da faculdade ou de contas reais no projeto novo.

## O que o assistente NÃO faz

Não cria contas reais no Gmail/Outlook, não configura SMTP, não fornece acesso ao GitHub, não instala automaticamente todas as dependências da internet sem autorização, não restaura a base histórica e não valida sozinho o relatório final. Essas operações exigem ações externas, autorização ou arquivos que não estavam no ZIP de código.
