# 09 — O que esta edição comprova e o que ainda falta testar

## Comprovado por inspeção de arquivos

- Estrutura organizada do código recebido, com FastAPI, interfaces, banco, Nginx e observabilidade.
- Compose de origem identificado e preservado em `docs/referencias/` apenas como referência.
- Compose de reprodução separado, com nome de projeto/portas alteráveis, sem `container_name` fixos, portas vinculadas a localhost.
- Assistente de configuração que cria `.env` local sem exibir senhas e scripts que não modificam os containers `snowtech-facul-*`.
- Evidências históricas selecionadas, marcadas com proveniência e hashes.
- Validações **estáticas** de sintaxe Bash/Python/YAML e integridade da distribuição, conforme realizadas na preparação.

## Pendente de comprovação real em VM nova

- `docker compose up --build -d` concluir com sucesso no computador de outra pessoa.
- Conectividade entre todos os serviços, prontidão e observabilidade.
- Login do colaborador e cliente demonstrativo, geração e persistência de pagamentos.
- Funcionamento completo das nove áreas SNOWINN e dos dashboards.
- Logs no Loki e seis alvos UP no Prometheus após iniciar os serviços.
- Registro real e recuperação dos incidentes simulados quando a equipe optar por refazer os testes.
- Revisão manual de todas as capturas/relatórios antes de tornar o GitHub público.

## Dados históricos não reproduzidos automaticamente

Uma base nova não contém as quatro ocorrências `INC-001` a `INC-004` encerradas com tempos médios de **MTTD 26,34 s** e **MTTR 84,62 s**. Esses resultados pertencem à instalação acadêmica anterior. O `seed` cria **dados novos de demonstração** opcionais, não reconstitui a linha do tempo antiga. Diferenças entre gráficos, métricas e dados antigos dependem das janelas de medição.

## Dependências reais

O processo exige sistema Linux compatível, Docker Engine, Docker Compose v2, Python 3, curl, recursos da VM, conectividade para obter imagens ainda ausentes e permissão para iniciar containers. Não é tecnicamente possível eliminar todas essas dependências apenas com um script no repositório.

## Segurança

Ferramentas com montagens do host, Viewer anônimo do Grafana e rede local são aceitáveis apenas no contexto controlado do laboratório. Não exponha na internet, nem reutilize credenciais reais. Uma revisão de hardening, TLS, retenção, privacidade e continuidade seria necessária antes de qualquer implantação real.
