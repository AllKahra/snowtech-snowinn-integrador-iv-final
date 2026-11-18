# 06 — Evidências, prints e relatórios: onde colocar cada um

## Duas categorias distintas

**Históricas da faculdade:** consultas e capturas referentes às Sprints 1–3 do Kali original, com datas e janelas já encerradas. O subconjunto revisado e identificado neste repositório está em `evidencias/publicadas/`, com `SHA256SUMS.txt`. **Não** significa que esse histórico foi recriado na instalação nova.

**Novas de reprodução:** capturas e logs gerados após clonar este repositório em VM limpa. Salve primeiro em `evidencias/privadas/` (ignorada pelo Git), revise e só depois copie manualmente para `evidencias/publicadas/`.

```text
evidencias/
├── README.md
├── publicadas/
│   ├── README.md
│   ├── SHA256SUMS.txt
│   └── <registros-historicos-revisados>
└── privadas/                  # gerada localmente, nao versionada

docs/relatorios/
├── README.md
└── <PDF-final-aprovado-pela-equipe>
```

## Nomeação recomendada para prints novas

Use `AAAA-MM-DD_R3-09_targets_6-up.png`, `AAAA-MM-DD_R3-20_alerta-firing.png`, `AAAA-MM-DD_verificacao-ambiente.png`, e nomes equivalentes que reflitam a **prova real**, com horário/janela e local de coleta. A foto da disponibilidade não substitui um registro histórico de SQL, e logs de outro momento não provam causalidade direta.

## Checklist para publicar uma captura

1. Confirme que o serviço e as portas são do ambiente pretendido (original ou reprodução).
2. Registre **fonte**, **horário**, **janela temporal** e **objetivo** da captura.
3. Retire/tarne ilegíveis senhas, tokens, cookies, dados pessoais, IPs não necessários e segredos de configuração.
4. Separe captura original preservada localmente da versão revisada publicada.
5. Calcule `sha256sum ARQUIVO` para anexar um valor de referência de integridade, mas saiba que hash **não é** assinatura digital ou prova isolada de autoria.
6. Não publique um PDF com placeholders `[INSERIR PRINT]` como se já estivesse finalizado.

## Relatório final

O material recebido incluiu várias versões documentais e uma base textual extensa. **Não foi possível determinar de forma inequívoca qual PDF é o definitivo aprovado pela equipe.** Por isso nenhum rascunho foi promovido automaticamente a `docs/relatorios/`. Quando o grupo escolher e revisar o relatório, inclua-o nessa pasta e atualize o README correspondente. O projeto funcional pode ser publicado antes; o documento pode ser acrescentado num segundo commit.
