# Manifesto de proveniência e mudanças intencionais

## Fonte da edição final

O **ZIP de origem** foi `SNOWINN_SPRINT3_COMPLETO.zip`, criado a partir da pasta que o Docker identificou como a instalação da faculdade: `SNOWINN_TESTE_FACULDADE/snowinn-snowtech-integrador-iv-main`. O container `snowtech-facul-api` indicou que foi criado usando `docker-compose.faculdade.yml`; o projeto Compose do laboratório se chamava `snowinn-teste-faculdade`.

## Código funcional preservado

Os componentes de negócio de `backend/main.py`, `backend/studio_extensions.py`, `backend/observability.py`, `frontend-snowtech/index.html`, `frontend-snowinn/index.html`, configurações Nginx e observabilidade foram copiados da fonte **sem substituí-los por backups/versões anteriores**.

## O que mudou nesta edição para facilitar reprodução

- `docker-compose.yml`: versão autônoma de reprodução, sem `container_name` fixos, com nome de projeto configurável e portas externas escolhíveis, inicialmente diferentes do ambiente antigo, vinculadas ao loopback `127.0.0.1`.
- `backend/seed_demo.py`: extensão opcional para criar um cliente fictício durante o seed, além do colaborador já existente. O usuário pode desativar a criação no assistente.
- `setup.sh`, `assistente.sh`, `scripts/*.sh`, `scripts/configurar.py`: configuração guiada, instalação, operação, checagens, publicação e segurança; não alteram o projeto de faculdade.
- `README.md`, `COMECE_AQUI.md` e `docs/`: documentação passo a passo para não especialistas.
- `evidencias/publicadas/`: pequeno conjunto de registros **históricos identificados** do ZIP fonte com SHA-256; não representam uma execução nova.
- `docs/referencias/compose-origem-faculdade.yml`: cópia **somente para comparação**, não é usada pelos scripts.

## Excluído intencionalmente

- `.env` original, senhas, tokens e volumes ativos.
- Backups `.bak*`, pastas de experimento como `.snowinn-ui-v2`, Compose antigo de raiz e scripts de fases anteriores.
- SQLs de exportação, CSVs de estado intermediário e bancos anteriores não auditados.
- Relatório PDF definitivo, porque houve várias versões e ainda não foi explicitamente escolhida uma **versão final aprovada** para esta edição. Há instruções para anexá-lo após revisão.

## Nível de validação

Foram verificadas **estrutura e sintaxe**, incluindo testes estáticos descritos no checklist. A preparação **não tem acesso ao daemon Docker da VM do usuário e não executou uma reprodução completa**. Um primeiro `docker compose up`, os logins e os fluxos de pagamento em VM nova ainda devem ser testados. Nenhuma instrução deste pacote é autorização para testar sistemas externos.

**Esta edição é INDEPENDENTE do repositório GitHub anterior**; o assistente de publicação impede o envio ao endereço antigo conhecido. O repositório novo deve ser fornecido pela própria equipe no momento da publicação.
