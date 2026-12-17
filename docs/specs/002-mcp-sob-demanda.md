# Spec 002: MCP local pesado fica desligado e é ligado sob demanda

Estado: rascunho, aguardando aprovação do responsável.

## Pedido

17/12, depois de liberar RAM encerrando o Playwright MCP de 6 sessões: "Vamos criar algum hook ou skill que pergunta, mas verifica quais agentes e sessões usaram pra ver se tem padrão, o que me facilitaria em fazer isso." Na conversa, o responsável explicou que a pergunta é "quer usar ...?", feita quando a sessão vai precisar do MCP.

Decisões do responsável, por modal, em 17/12:
- Fluxo: ligar sob demanda. A limpeza que pergunta às sessões abertas antes de encerrar fica fora.
- Escopo: todo MCP local de sessão (servidor que sobe como processo filho do `claude`), não só o Playwright.
- O levantamento de padrão de uso dos últimos 30 dias entra como subcomando e só sugere; não muda settings sozinho.

## Problema

Plugin com MCP local sobe um processo em toda sessão, usada ou não. O Playwright MCP custava de 150 a 230 MB por sessão (npm exec + node), cerca de 1,1 GB com 6 sessões abertas. Em 30 dias (627 sessões), ele foi usado em ~14 (2%), quase todas da sessão principal em revisão visual; o projeto que mais usa é o asten-super-app (4 de 16 sessões). Em 17/12 o plugin foi desligado no escopo do usuário (`enabledPlugins` com `false` em `settings.json`). Falta um jeito fácil e lembrado de ligá-lo quando a sessão precisa.

## Fatos de plataforma (verificados na doc do Claude Code em 17/12)

1. Com a sessão aberta, `/plugin enable <plugin>` seguido de `/reload-plugins` liga o plugin e conecta o MCP dele. A recarga pode ser segurada para proteger o cache de prompt; aí é `/reload-plugins --force`. Ligar no meio da sessão invalida o cache dali em diante.
2. Para uma sessão só, ao abrir: `claude --settings '{"enabledPlugins":{"<plugin>":true}}'`.
3. `claude plugin enable --scope local` grava em `.claude/settings.local.json` do projeto e vale para todas as sessões futuras dele.
4. Hook não liga plugin nem faz ferramenta aparecer; só injeta contexto ou bloqueia o prompt. O Claude também não roda comando de barra: quem digita `/plugin` e `/reload-plugins` é o responsável.

## Regra

1. **Lista de MCP sob demanda**: `hooks/dados/mcp-sob-demanda.json`, um item por plugin: `plugin` (id), `nome` (como aparece na pergunta), `ferramentas` (prefixo, ex.: `mcp__plugin_playwright_playwright__`), `palavras` (gatilhos no prompt) e `projetos` (pastas onde o padrão mostra uso). Item inicial: Playwright, com palavras como "screenshot", "conferir a tela", "revisão visual", "e2e", "navegador", "playwright" e projeto `~/dev/asten/super-app`.
2. **Hook `hooks/mcp-sob-demanda.sh`** (UserPromptSubmit, registrado no `settings.json`): para cada item da lista, se o prompt casa uma palavra ou o cwd está num dos projetos, e o plugin não está rodando nesta sessão (nenhum processo filho do `claude` pai com o pacote do MCP), injeta `additionalContext` pedindo ao Claude que, antes de precisar das ferramentas, pergunte por modal "Quer usar o {nome} nesta sessão?", com as opções da pergunta aberta 2, e, se a resposta for sim, diga ao responsável os dois comandos do fato 1. Dispara no máximo uma vez por sessão e por plugin (marca em `~/.cache/claude-lembrete/mcp-sob-demanda/<session_id>`). Não bloqueia o prompt.
3. **Skill `mcp-sob-demanda`** (`skills/mcp-sob-demanda/SKILL.md`):
   - Sem subcomando: explica o fluxo da regra 2, os comandos do fato 1 e do fato 2, e lembra de oferecer `/plugin disable` + `/reload-plugins` quando o uso acabar numa sessão longa.
   - `padrao`: roda `skills/mcp-sob-demanda/padrao.py` (o levantamento feito em 17/12), que lê os registros de `~/.claude/projects/` dos últimos N dias (padrão 30) e mostra, por MCP, quantas sessões usaram, em que projetos e se foi a sessão principal ou subagente. Termina com sugestões: plugin ligado e pouco usado para desligar, projeto com uso frequente para entrar em `projetos` da lista. Não altera `settings.json` nem a lista; quem decide é o responsável.
4. **Desligar plugin pesado** continua manual, por `claude plugin disable <plugin> --scope user`, citado na skill. Plugin novo com MCP local entra na lista quando for desligado.

## Critérios de aceite

- Dado o Playwright desligado e uma sessão nova em `~/TCC`, quando o prompt é "resume o capítulo 2", então o hook não injeta nada.
- Dado o Playwright desligado, quando o prompt é "confere a tela de login com screenshot", então o hook injeta o contexto com a pergunta "Quer usar o Playwright nesta sessão?" e os comandos do fato 1.
- Dado uma sessão aberta em `~/dev/asten/super-app`, quando chega o primeiro prompt, então o hook injeta o contexto mesmo sem palavra-gatilho.
- Dado que o hook já injetou nesta sessão, quando outro prompt casa de novo, então não injeta outra vez.
- Dado que o Playwright MCP está rodando como filho da sessão, quando o prompt casa, então o hook não injeta nada.
- Dado JSON de lista inválido ou ausente, quando o hook roda, então sai 0 sem saída e não trava o prompt.
- `/mcp-sob-demanda padrao` imprime a tabela por MCP com sessões, projetos e quem chamou, e as sugestões, sem escrever arquivo fora do scratchpad.

## Testes de aceite

- `hooks/testes/test_mcp_sob_demanda.sh` (ou no formato dos testes que já existem em `hooks/testes/`): um caso por critério do hook, alimentando o payload JSON pelo stdin, com `session_id` e `cwd` falsos e a lista apontada por variável de ambiente para um arquivo de teste. O caso "MCP rodando" simula o processo filho.
- `python3 -I skills/mcp-sob-demanda/padrao.py --dias 30` com uma pasta de registros de teste (2 sessões, uma com `mcp__plugin_playwright_*` e outra sem) e saída conferida.
- Limite das provas: nenhum teste prova que o Claude de fato faz a pergunta por modal nem que `/reload-plugins` sobe o MCP; isso fica para uma conferência manual numa sessão real, marcada como não verificada até lá.

## Fora do escopo

- A limpeza que pergunta às sessões abertas e encerra os MCPs sem uso.
- Mudar o hook `recursos-orfaos.sh`.
- Ligar o plugin pelo próprio Claude, que não roda comando de barra.
- Alias no `.zshrc` para abrir sessão com o Playwright ligado (arquivo pessoal do responsável; a skill só mostra o comando).
- O Claude in Chrome, que não sobe processo por sessão.

## Perguntas abertas

1. **Gatilho.** Recomendação: palavras e projetos, como na regra 1. Alternativas: só projetos (pergunta menos, mas perde a revisão visual fora deles) ou só palavras.
2. **Opções da pergunta.** Recomendação: "Usar o Claude in Chrome (já ligado, sem memória extra)" primeiro, depois "Ligar o Playwright (invalida o cache)" e "Sem navegador". Alternativa: só "Ligar o Playwright" e "Não".
3. **Modo noite.** Sessão da noite não pode perguntar. Recomendação: o item da fila em `docs/noite-fila.json` ganha um campo `plugins` e o orquestrador abre a sessão com `--settings` ligando-os (fato 2); isso mexe na skill `modo-noite` e pode virar spec própria. Alternativa: na noite, sem Playwright.
