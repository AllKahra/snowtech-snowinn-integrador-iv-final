# 02 — Arquitetura SNOWTECH + SNOWINN: por dentro do sistema

## Entrada única

O usuário acessa o **Nginx** em uma porta local escolhida no assistente, inicialmente `28080` nesta nova edição. O Nginx distribui as rotas:

| Rota | Quem atende | O que faz |
|---|---|---|
| `/` | SNOWTECH | Interface de clientes, operações fictícias |
| `/snowinn/` | SNOWINN | Interface de colaboradores, segurança, incidentes e governança |
| `/api/` | FastAPI | Cadastro, login, pagamentos, histórico, consultas operacionais |
| `/grafana/` | Grafana | Investigação técnica, gráficos, logs e métricas |

Ambas as interfaces consultam a **mesma API**, que utiliza **PostgreSQL** para persistir dados de negócio, eventos de segurança, incidentes e riscos. SNOWTECH e SNOWINN **não são bancos ou backends independentes**.

## Observabilidade e resposta

```text
                  ┌────────── Prometheus ─────── Alertmanager
FastAPI (métricas)┤               ▲
                  │               ├── Node Exporter (host)
                  │               └── cAdvisor (containers)
                  └── PostgreSQL (negócio e governança)

Logs Docker ──► Grafana Alloy ──► Loki

Grafana ──► consultas Prometheus, Loki e PostgreSQL (somente leitura no banco)
SNOWINN ──► consultas autenticadas de operações/segurança pela API
```

O Prometheus avalia as regras `SnowtechApiDown`, `SnowtechHighLatency` e `SnowtechHigh5xx`; Alertmanager recebe os alertas disparados. Um **alerta não cria automaticamente um incidente formal**; a correlação, investigação e registro fazem parte da gestão operacional.

## Containers e serviços auxiliares

**Dez serviços contínuos:** `postgres`, `api`, `nginx`, `prometheus`, `node-exporter`, `cadvisor`, `loki`, `alloy`, `alertmanager` e `grafana`.

**Dois serviços de execução pontual:** `migrate` (criação/extensão de tabelas e papéis SQL) e `seed` (colaborador, cliente opcional, dados demo opcional). Esses dois podem aparecer como `Exited (0)` após concluir corretamente.

## A versão de origem e a nova versão

`docs/referencias/compose-origem-faculdade.yml` preserva uma cópia do Compose usado no laboratório para **consulta histórica apenas**: tinha nomes fixos como `snowtech-facul-api` e entrada web na porta `18080` configurada pelo `.env` de origem.

A edição **reproduzível** usa somente o `docker-compose.yml` da raiz, **sem nomes de container fixos**, com nome Docker próprio e portas locais selecionadas no assistente. Os arquivos fonte da API, SNOWTECH e SNOWINN permanecem baseados na versão em funcionamento no laboratório.

**Limite importante:** nomes e volumes da nova instalação são isolados por nome de projeto Docker, mas ferramentas que leem o HOST, como cAdvisor e Alloy, podem observar outros containers da máquina. Para não misturar as evidências da faculdade com as de reprodução, os scripts bloqueiam iniciar na mesma VM quando detectam `snowtech-facul-*` ativos. Use VM separada para o ensaio completo.

## Controles e limites

A aplicação inclui JWT, hash de senhas, RBAC, rate limiting e eventos; Grafana utiliza Viewer anônimo **somente em laboratório** para incorporação. O Compose novo restringe as portas do host a `127.0.0.1`. Não é arquitetura de produção, e o cAdvisor requer acesso privilegiado ao ambiente de teste.

O **diagrama visual oficial** descrito no relatório pode ser incluído depois de conferido o arquivo aprovado. Não substituímos a imagem oficial por uma versão gerada ou antiga.
