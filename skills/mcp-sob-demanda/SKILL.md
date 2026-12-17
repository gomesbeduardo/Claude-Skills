---
name: mcp-sob-demanda
description: Use quando a tarefa precisa de um navegador ou de um MCP que está desligado (Playwright e outros plugins com MCP local pesado), quando o hook mcp-sob-demanda lembra de perguntar, e em `/mcp-sob-demanda padrao` para ver quais projetos e agentes usaram cada MCP nos últimos dias. Explica como ligar o plugin só na sessão que precisa.
---

# MCP sob demanda

Plugin com MCP local pesado (Playwright, por exemplo) fica desligado e entra só na sessão que o usa, para não ocupar memória nas outras.

## Sem subcomando: o fluxo

- A lista `~/.claude/hooks/dados/mcp-sob-demanda.json` guarda os plugins mantidos desligados. Cada item tem `plugin`, `nome`, `ferramentas`, `palavras`, `projetos` e `processo`.
- O hook `~/.claude/hooks/mcp-sob-demanda.sh`, no `UserPromptSubmit`, lembra o Claude de perguntar quando o prompt traz uma palavra da lista ou a sessão roda num projeto da lista.
- Sem o lembrete, se o Claude julga que a tarefa precisa de um desses MCPs, ele pergunta do mesmo jeito.

A pergunta é um modal: "Quer usar o {nome} nesta sessão?", com as opções nesta ordem:

1. "Sim, ligar o {nome}"
2. "Não"
3. "Usar o Claude in Chrome" (já está ligado e não gasta memória extra)

Se a resposta for sim, o Claude diz ao responsável os comandos abaixo. O Claude não executa comando de barra e hook não liga plugin: quem digita é o responsável.

- Na sessão aberta: `/plugin enable <plugin>` e depois `/reload-plugins`. Ligar no meio da sessão invalida o cache do prompt. Se o `/reload-plugins` ficar retido para proteger o cache, use `/reload-plugins --force`.
- Quando a necessidade já é conhecida antes de abrir a sessão: `claude --settings '{"enabledPlugins":{"<plugin>":true}}'`. Vale só para essa sessão.
- `claude plugin enable <plugin> --scope local` grava em `.claude/settings.local.json` e vale para todas as sessões futuras do projeto. Só proponha quando o projeto usa o plugin com frequência.

Numa sessão longa, quando o uso acabou, o Claude oferece `/plugin disable <plugin>` e `/reload-plugins` para liberar a memória.

Desligar um plugin pesado é manual: `claude plugin disable <plugin> --scope user`. Um plugin novo com MCP local entra na lista quando é desligado.

## Subcomando `padrao`

Mostra, a partir das transcrições locais, quais sessões, projetos e agentes usaram cada servidor MCP, e sugere mudanças na lista. Só imprime: não grava a lista, o `settings.json` nem arquivo nenhum.

```
python3 -I ~/.claude/skills/mcp-sob-demanda/padrao.py [--dias N] [--raiz DIR] [--lista ARQ] [--settings ARQ] [--instalados ARQ]
```

- `--dias`: janela em dias (padrão 30).
- `--raiz`: pasta das transcrições (padrão `~/.claude/projects`).
- `--lista`: lista de plugins desligados (padrão `~/.claude/hooks/dados/mcp-sob-demanda.json`).
- `--settings`: `settings.json` com `enabledPlugins` (padrão `~/.claude/settings.json`).
- `--instalados`: `installed_plugins.json` (padrão `~/.claude/plugins/installed_plugins.json`). Dele vêm o nome do plugin no manifesto, que forma o nome do servidor (`plugin_<nome>_<srv>`), e a informação de que o plugin tem servidor local.

Para cada servidor, a saída traz as sessões que o usaram sobre o total, as sessões por projeto e as chamadas da sessão principal e de cada tipo de subagente. No fim vêm duas sugestões:

- Projeto com uso em pelo menos 20% das sessões (e em pelo menos 2 sessões) que ainda não está em `projetos` do item: adicionar à lista.
- Plugin ligado em `enabledPlugins` e usado em menos de 2% das sessões: desligar. Só vale para plugin instalado com servidor MCP local (stdio, com `command`); plugin com MCP `http` ou fora do `installed_plugins.json` não entra.

Arquivo de lista ou de settings ausente: a sugestão correspondente some, sem erro.

Teste: `python3 -I ~/.claude/skills/mcp-sob-demanda/test_padrao.py`.
