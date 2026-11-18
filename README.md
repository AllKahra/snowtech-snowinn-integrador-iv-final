# SNOWTECH & SNOWINN

### Projeto Integrador IV — Segurança Cibernética | Edição final organizada

**Uma FinTech simulada, monitorada e investigável.** O cliente utiliza a **SNOWTECH** para autenticação, carteira e pagamentos fictícios. O colaborador utiliza a **SNOWINN** para acompanhar disponibilidade, desempenho, logs, alertas, incidentes, riscos e indicadores de governança.

> **Novo por aqui?** Abra **[COMECE_AQUI.md](COMECE_AQUI.md)**. Você não precisa saber Docker ou Git para entender os passos.
>
> **Vai publicar no GitHub agora e testar depois?** Na pasta extraída, execute `./assistente.sh` e escolha **1 — Publicar**. Esse caminho não inicia Docker.

## 1. Escolha seu objetivo

| Eu quero… | Faça isto | Explicação |
|---|---|---|
| Publicar esta edição em um **GitHub novo** | `./assistente.sh` → **1** | Pede o link do novo repositório, verifica arquivos e pede confirmação antes de commit e push |
| Instalar do zero em uma **VM nova** | `./assistente.sh` → **2** | Pergunta portas, e-mails de teste, usuários e senhas; grava `.env` local |
| Verificar se está funcionando | `./assistente.sh` → **3** ou `./verify.sh` | Confere containers, banco, páginas e endpoints de observabilidade |
| Iniciar ou parar esta cópia | `./start.sh` / `./stop.sh` | Usa somente o projeto Docker desta edição; **preserva os volumes** |
| Ler a arquitetura, as regras e resultados | Consulte `docs/` | Guias numerados, glossário, reprodução, segurança e evidências |

**Importante:** publicar **não instala** o ambiente. A instalação exige Docker, Docker Compose v2 e acesso à internet para baixar imagens, quando ainda não estão disponíveis.

## 2. Arquitetura em uma imagem textual

```mermaid
flowchart TD
  A[Cliente / Colaborador] --> N[Nginx - porta local configuravel]
  N --> S[SNOWTECH - site do cliente]
  N --> I[SNOWINN - site do colaborador]
  N --> API[FastAPI - /api/]
  N --> G[Grafana - /grafana/]
  API --> DB[(PostgreSQL)]
  API --> P[Prometheus - metricas]
  API --> L[Loki - logs]
  API --> AM[Alertmanager - alertas]
  NE[Node Exporter] --> P
  CA[cAdvisor] --> P
  P --> AM
  D[Logs Docker] --> AL[Grafana Alloy]
  AL --> L
  P --> G
  L --> G
  DB --> G
```

O diagrama representa os **caminhos funcionais e consultas**; não implica que todas as setas sejam ligações de rede diretas. As rotas de entrada são `/` (SNOWTECH), `/snowinn/` (SNOWINN), `/api/` (FastAPI) e `/grafana/` (Grafana). Para a descrição técnica detalhada, consulte [Arquitetura](docs/02-ARQUITETURA.md).

## 3. O que foi implementado

- **Negócio:** autenticação e perfis cliente/colaborador, saldo e carteira, pagamento simulado, histórico persistido.
- **Segurança:** hash de senhas, JWT, RBAC, revogação de sessão, bloqueio após falhas, rate limiting por origem, eventos de segurança.
- **Observabilidade:** métricas do host e containers, disponibilidade da API, latência P95, HTTP 5xx, logs centralizados e regras Prometheus.
- **Investigação:** incidentes com linha do tempo e Casebook, exportação de evidências, risco estrutural e matriz operacional.
- **Governança:** KPIs, KRIs, metas e indicadores dos incidentes.

Os testes históricos documentaram quatro incidentes de laboratório, mas **uma instalação nova não contém os mesmos eventos**, pois volumes e registros reais do PostgreSQL **não são publicados**. O seed opcional pode criar **um incidente de demonstração aberto**, diferente desses quatro. Consulte [Testes e resultados](docs/05-TESTES_E_RESULTADOS.md).

## 4. Estrutura do repositório

```text
projeto-final/
├── assistente.sh               # menu de publicacao, instalacao e verificacao
├── setup.sh / start.sh / stop.sh / verify.sh
├── README.md / COMECE_AQUI.md / MANIFESTO_DA_EDICAO.md
├── backend/                   # FastAPI e regras de negocio
├── database/                  # criacao de tabelas e migracoes
├── frontend-snowtech/         # site do cliente
├── frontend-snowinn/          # site interno do colaborador
├── nginx/                     # proxy reverso
├── monitoring/                # Prometheus, Alloy, Loki e Alertmanager
├── grafana/                   # dashboards e fontes de dados
├── docker-compose.yml         # unica configuracao executavel de reproducao
├── scripts/                   # assistentes e ferramentas detalhadas
├── docs/                      # guias explicativos por assunto
└── evidencias/publicadas/     # selecao identificada de registros historicos
```

Nenhum `.env`, token, senha, volume de PostgreSQL ou backup privado precisa ser publicado. O Compose **antigo da faculdade** foi guardado como referência em `docs/referencias/`, fora do caminho de execução.

## 5. Portas da nova instalação

| Componente | Porta inicial sugerida | Onde abrir na VM |
|---|---:|---|
| SNOWTECH | 28080 | `http://localhost:28080/` |
| SNOWINN | 28080 | `http://localhost:28080/snowinn/` |
| Grafana incorporado | 28080 | `http://localhost:28080/grafana/` |
| Prometheus Targets | 29090 | `http://localhost:29090/targets` |
| Loki | 23100 | `http://localhost:23100/ready` |
| Alertmanager | 29093 | `http://localhost:29093/` |
| Grafana direto | 23000 | `http://localhost:23000/` |

**Esses valores são alteráveis pelo assistente.** Foram escolhidos para não coincidir com as portas históricas `18080`, `19090`, `13100` e `13000` na máquina da faculdade. As portas externas são ligadas a `127.0.0.1` (somente acesso local). O acesso a partir do Windows hospedeiro pode requerer rede ou encaminhamento de portas na VM.

## 6. Segurança e limites

Esta é uma **demonstração acadêmica**, não um serviço bancário real nem um sistema pronto para produção. O Grafana mantém acesso **Viewer anônimo no laboratório** para integração com o painel, e o cAdvisor lê informações do host. Não publique esta aplicação na internet sem hardening, autenticação corporativa, TLS, isolamento e revisão de permissões. Nunca faça testes contra sistemas externos.

Não foi possível executar Docker nesta preparação: a sintaxe e as configurações podem ser avaliadas, mas o teste efetivo de instalação em VM limpa **deve ser feito depois da publicação**. O [checklist de aceite](docs/CHECKLIST_DE_ENTREGA.md) discrimina essas etapas.

## 7. Manuais de navegação

| Documento | Assunto |
|---|---|
| [COMECE_AQUI.md](COMECE_AQUI.md) | Passo a passo para iniciantes |
| [docs/01-PASTAS.md](docs/01-PASTAS.md) | Para que serve cada pasta |
| [docs/02-ARQUITETURA.md](docs/02-ARQUITETURA.md) | Comunicação e fluxo de dados |
| [docs/03-INSTALACAO.md](docs/03-INSTALACAO.md) | Preparação e configuração guiada |
| [docs/04-VALIDACAO.md](docs/04-VALIDACAO.md) | Como confirmar que funcionou |
| [docs/05-TESTES_E_RESULTADOS.md](docs/05-TESTES_E_RESULTADOS.md) | Diferença entre evidência histórica e teste novo |
| [docs/06-EVIDENCIAS.md](docs/06-EVIDENCIAS.md) | O que subir e como organizar prints |
| [docs/07-PUBLICACAO_GITHUB.md](docs/07-PUBLICACAO_GITHUB.md) | Publicação em repositório NOVO |
| [docs/08-PROBLEMAS_COMUNS.md](docs/08-PROBLEMAS_COMUNS.md) | Solução de problemas comuns |
| [docs/09-LIMITACOES.md](docs/09-LIMITACOES.md) | O que ainda falta comprovar |
| [docs/10-CREDENCIAIS_E_SEGURANCA.md](docs/10-CREDENCIAIS_E_SEGURANCA.md) | Contas, senhas, recuperação, privacidade |
| [docs/11-DEMONSTRACAO.md](docs/11-DEMONSTRACAO.md) | Roteiro de apresentação para avaliador |

**Proveniência:** esta edição foi montada a partir do ZIP recebido da instalação `SNOWINN_TESTE_FACULDADE` e mantém o código principal da aplicação. As mudanças deliberadas de portabilidade estão no [manifesto](MANIFESTO_DA_EDICAO.md).
