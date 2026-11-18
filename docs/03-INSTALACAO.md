# 03 — Instalação guiada do zero (em VM nova)

Este roteiro serve para uma **instalação de reprodução**, não para substituir o ambiente `SNOWINN_TESTE_FACULDADE`. Use **Kali Linux, Debian ou Ubuntu** em máquina/VM separada, com permissão administrativa e internet para obter imagens Docker.

## Etapa 1 — Conferir máquina e programas

Abra um terminal e execute: `pwd`, `python3 --version`, `git --version`, `docker --version` e `docker compose version`.

Se `docker` não estiver instalado, em Kali/Debian/Ubuntu pode ser necessário:

```bash
sudo apt update
sudo apt install -y git curl openssl python3 docker.io
sudo systemctl enable --now docker
```

O pacote Compose v2 depende dos repositórios disponíveis. Verifique `apt-cache policy docker-compose-v2 docker-compose-plugin` e instale o pacote disponível, **ou siga a documentação oficial do Docker** para sua distribuição. Confirme novamente `docker compose version`. O uso de Docker pode exigir `sudo`; os scripts detectarão automaticamente quando for necessário.

**Não copie comandos de remoção de volumes**, como `docker compose down -v`, para resolver problemas.

## Etapa 2 — Entrar no repositório novo

```bash
cd ~/Downloads
# Troque pelo endereço REAL do NOVO GitHub:
git clone https://github.com/SEU_USUARIO/SEU_REPOSITORIO_NOVO.git
cd SEU_REPOSITORIO_NOVO
ls -la
```

Se usar o ZIP recebido antes de publicar, entre na pasta que contém `assistente.sh`. Não use a pasta antiga da faculdade.

## Etapa 3 — Abrir o assistente

```bash
./assistente.sh
```

Escolha **2 — Configurar `.env` guiado e opcionalmente instalar**. O programa explicará cada pergunta:

1. **Nome do projeto Docker:** nome que isola containers, redes e volumes desta cópia; padrão `snowinn-integrador-final`.
2. **Portas locais:** do site, Prometheus, Loki, Alertmanager e Grafana; sugere portas diferentes das do ambiente da faculdade. O assistente verifica se cada porta está livre e permite escolher outra.
3. **Banco PostgreSQL:** nome do banco, usuário interno e senha.
4. **JWT:** gera automaticamente um segredo aleatório usado na assinatura de tokens. Não precisa escolher.
5. **Grafana:** usuário administrador e senha do Grafana; senha separada para o acesso de leitura do PostgreSQL.
6. **SNOWINN:** e-mail e senha para um **colaborador local de demonstração**.
7. **SNOWTECH:** opção para criar um **cliente de demonstração** com e-mail e senha próprios. Se não escolher, você poderá cadastrar um cliente pelo site.
8. **Dados demonstrativos:** opção para gerar um risco estrutural e um incidente aberto de exemplo; **não recria os quatro incidentes encerrados do relatório**.
9. **Resumo sem senhas:** revise portas e logins. Confirme a criação do `.env`.
10. **Iniciar Docker agora?:** confirme somente se estiver numa VM isolada; senão responda `n`.

> `analista@snowinn.local` e `cliente@snowtech.local` são nomes de usuário de teste. **Não precisam receber mensagens, nem existir na internet.** O projeto não cria contas de e-mail reais e não envia e-mail automático.

### Como as senhas funcionam

Para cada senha, escolha **gerar automaticamente** ou **digitar sua própria senha**. Se digitar manualmente, o terminal oculta a entrada e pede confirmação. Por compatibilidade com as variáveis Docker e a URL do banco, as senhas manuais aceitam letras, números, ponto, hífen e underscore (mínimo 12 caracteres). As senhas geradas pelo script são longas e aleatórias.

O arquivo `.env` é escrito com permissão `600`, fica fora do Git e **não é mostrado no terminal**. Se você optar por senhas geradas, poderá consultá-las **somente na sua VM**, abrindo esse `.env` em um editor local. Não envie prints ou cópias dele.

**Se `.env` já existir, o assistente não o altera**. Ele não faz reset de senhas existentes do PostgreSQL: bancos inicializados preservam credenciais no volume e alterá-las exige procedimento próprio. Caso você esqueça alguma, consulte `docs/10-CREDENCIAIS_E_SEGURANCA.md`.

## Etapa 4 — Iniciar os containers (somente VM isolada)

```bash
./start.sh
```

O Docker compõe os serviços `postgres`, `migrate`, `seed`, `api`, `nginx`, `prometheus`, `node-exporter`, `cadvisor`, `loki`, `alloy`, `alertmanager` e `grafana`. Os dois serviços `migrate` e `seed` são temporários (one-shot); por isso é esperado que **dez** serviços principais fiquem em execução.

O programa impede o início da reprodução quando detecta `snowtech-facul-*` em execução nessa mesma VM, porque a coleta de logs e métricas do host poderia ficar misturada.

## Etapa 5 — Conferir operação

```bash
./verify.sh
```

O resumo deve mostrar `FALHAS: 0`. Caso contrário, examine os logs específicos sem apagar volumes:

```bash
docker compose -f docker-compose.yml ps -a
docker compose -f docker-compose.yml logs --tail=60 api
```

Os scripts usam explicitamente o nome Docker configurado no `.env`; ao investigar manualmente, execute `docker compose -p snowinn-integrador-final -f docker-compose.yml ...` ou substitua pelo nome que você escolheu.

## Etapa 6 — Testar pelo navegador na própria VM

- `http://localhost:28080/` — SNOWTECH (cliente).
- `http://localhost:28080/snowinn/` — SNOWINN (colaborador).
- `http://localhost:28080/grafana/` — Grafana incorporado.
- `http://localhost:29090/targets` — seis alvos monitorados (depois de estabilizar a coleta).

Os números acima são **padrões**; use os que escolheu no assistente, exibidos também em `./assistente.sh` → **6**.

## Etapa 7 — Depois de reiniciar

```bash
./start.sh
./verify.sh
```

Para parar apenas a reprodução, sem remover volumes: `./stop.sh`.

## Limitações explícitas

Os arquivos de código e infraestrutura são reproduzíveis **em princípio**, mas ainda não foi executado um ensaio completo em VM limpa neste pacote de preparação. O acesso ao Registry para baixar imagens, a compatibilidade do Docker no host, as configurações de rede da VM e as permissões são dependências externas. Não podemos prometer instalação independente de sistema operacional, internet e Docker. O checklist de aceite contém o roteiro de comprovação.
