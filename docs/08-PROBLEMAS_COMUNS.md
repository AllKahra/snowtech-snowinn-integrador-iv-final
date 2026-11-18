# 08 — Solução de problemas sem destruir dados

| Sintoma | O que significa | Verificação segura |
|---|---|---|
| `git status: not a git repository` | Você está em pasta sem `.git` | Confirme `pwd`. Para a edição nova, use o menu de publicação. Não inicialize a pasta da faculdade sem querer. |
| `fatal: destination path already exists` | A pasta de clone já existe | Liste `ls -la` antes de excluir algo. Não use `rm -rf` como primeira solução. |
| `cd: no such file` | Caminho incorreto, possível espaço no nome | `ls -lb ~/Downloads` evidencia espaços finais. |
| `zsh: corrupt history file` | Histórico do shell danificado, não seu código | Os arquivos de projeto e Git não são afetados diretamente; resolva o histórico separadamente. |
| `docker compose ps` vazio | Pode ser outro nome de projeto | Use o menu → 6 e `docker compose -p NOME -f docker-compose.yml ps -a`. |
| Docker não instalado | Falta Docker Engine | Consulte `docs/03-INSTALACAO.md`; usar `sudo` apenas se necessário. |
| `docker compose` desconhecido | Compose v2 não está disponível | Instale o plugin/pacote adequado à distribuição e confirme `docker compose version`. |
| Porta ocupada | Outra aplicação já usa a porta local | O assistente pergunta outra porta. Não pare os containers da faculdade. |
| `snowtech-facul-*` detectado | Há instalação original funcionando no mesmo host | **É intencional:** scripts bloqueiam subir a reprodução; use outra VM para testar. Publicação Git continua permitida. |
| API não saudável | Banco, migração, seed ou build pode não estar pronto | Verifique `docker compose -p NOME -f docker-compose.yml ps -a` e `logs --tail=60 api`, `logs --tail=60 migrate`, `logs --tail=60 seed`. |
| Login inválido na instalação nova | E-mail/senha escolhidos no assistente ou dados ainda não semeados | Confira `.env` **somente localmente**, analise logs do seed, não publique senha. |
| Grafana em branco ou login | Serviço ou subpath incorreto | Confira URL `/grafana/`, configuração `GRAFANA_ROOT_URL` e o status do Grafana. |
| Prometheus Target DOWN | Scrape falhou | Veja `/targets` e qual alvo está DOWN; valide API e rede. |
| `http://localhost` abre só no Kali | `localhost` refere-se ao navegador atual | Para acesso do Windows à VM, configure rede/forwarding intencionalmente. O padrão é somente localhost por segurança. |
| `git push` recusado | Remoto com commit inicial, autenticação ou permissão | Não force; consulte `docs/07-PUBLICACAO_GITHUB.md`. |

### Comandos úteis de diagnóstico (sem revelar segredos)

```bash
pwd
ls -la
git status -sb
git remote -v
./assistente.sh
./verify.sh
```

**Não compartilhe:** `.env`, `docker compose config` completo (pode revelar variáveis de senha), tokens de login, hashes de senha individuais ou cookies. Não use `docker compose down -v` nem exclua volumes antigos para “tentar de novo”.
