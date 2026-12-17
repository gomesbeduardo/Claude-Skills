# Spec 002: MCP local pesado fica desligado e é ligado sob demanda

Estado: aprovada pelo responsável em 17/12, com as respostas às perguntas abertas aplicadas.

## Pedido

17/12, depois de liberar RAM encerrando o Playwright MCP de 6 sessões: "Vamos criar algum hook ou skill que pergunta, mas verifica quais agentes e sessões usaram pra ver se tem padrão, o que me facilitaria em fazer isso." Na conversa, o responsável explicou que a pergunta é "quer usar ...?", feita quando a sessão vai precisar do MCP.

Decisões do responsável, por modal, em 17/12:
- Fluxo: ligar sob demanda. A limpeza que pergunta às sessões abertas antes de encerrar fica fora.
- Escopo: todo MCP local de sessão (servidor que sobe como processo filho do `claude`), não só o Playwright.
- O levantamento de padrão de uso dos últimos 30 dias entra como subcomando e só sugere; não muda settings sozinho.
- Gatilho: palavra no prompt, projeto da lista e também quando o Claude julgar que a tarefa precisa do MCP.
- Opções da pergunta, nesta ordem: "Sim, ligar o {nome}", "Não" e, por último, "Usar o Claude in Chrome".
- Modo noite: o item da fila ganha um campo `plugins` e o orquestrador abre a sessão com `--settings`; isso vira spec própria, depois desta.

## Problema

Plugin com MCP local sobe um processo em toda sessão, usada ou não. O Playwright MCP custava de 150 a 230 MB por sessão (npm exec + node), cerca de 1,1 GB com 6 sessões abertas. Em 30 dias (627 sessões), ele foi usado em ~14 (2%), quase todas da sessão principal em revisão visual; o projeto que mais usa é o asten-super-app (4 de 16 sessões). Em 17/12 o plugin foi desligado no escopo do usuário (`enabledPlugins` com `false` em `settings.json`). Falta um jeito fácil e lembrado de ligá-lo quando a sessão precisa.

## Fatos de plataforma (verificados na doc do Claude Code em 17/12)

1. Com a sessão aberta, `/plugin enable <plugin>` seguido de `/reload-plugins` liga o plugin e conecta o MCP dele. A recarga pode ser segurada para proteger o cache de prompt; aí é `/reload-plugins --force`. Ligar no meio da sessão invalida o cache dali em diante.
2. Para uma sessão só, ao abrir: `claude --settings '{"enabledPlugins":{"<plugin>":true}}'`.
3. `claude plugin enable --scope local` grava em `.claude/settings.local.json` do projeto e vale para todas as sessões futuras dele.
4. Hook não liga plugin nem faz ferramenta aparecer; só injeta contexto ou bloqueia o prompt. O Claude também não roda comando de barra: quem digita `/plugin` e `/reload-plugins` é o responsável.

## Regra

1. **Lista de MCP sob demanda**: `hooks/dados/mcp-sob-demanda.json`, um item por plugin: `plugin` (id), `nome` (como aparece na pergunta), `ferramentas` (prefixo, ex.: `mcp__plugin_playwright_playwright__`), `palavras` (gatilhos no prompt) e `projetos` (pastas onde o padrão mostra uso). Item inicial: Playwright, com palavras como "screenshot", "conferir a tela", "revisão visual", "e2e", "navegador", "playwright" e projeto `~/dev/asten/super-app`.
2. **Hook `hooks/mcp-sob-demanda.sh`** (UserPromptSubmit, registrado no `settings.json`): para cada item da lista, se o prompt casa uma palavra ou o cwd está num dos projetos, e o plugin não está rodando nesta sessão (nenhum processo filho do `claude` pai com o pacote do MCP), injeta `additionalContext` pedindo ao Claude que, antes de precisar das ferramentas, pergunte por modal "Quer usar o {nome} nesta sessão?", com as opções, nesta ordem: "Sim, ligar o {nome}" (o responsável digita os comandos do fato 1; liga no meio da sessão e invalida o cache), "Não" e "Usar o Claude in Chrome" (já ligado, sem memória extra), e, se a resposta for sim, diga ao responsável os dois comandos do fato 1. Dispara no máximo uma vez por sessão e por plugin (marca em `~/.cache/claude-lembrete/mcp-sob-demanda/<session_id>`). Não bloqueia o prompt.
3. **Skill `mcp-sob-demanda`** (`skills/mcp-sob-demanda/SKILL.md`):
   - Sem subcomando: explica o fluxo da regra 2, os comandos do fato 1 e do fato 2, e lembra de oferecer `/plugin disable` + `/reload-plugins` quando o uso acabar numa sessão longa.
   - `padrao`: roda `skills/mcp-sob-demanda/padrao.py` (o levantamento feito em 17/12), que lê os registros de `~/.claude/projects/` dos últimos N dias (padrão 30) e mostra, por MCP, quantas sessões usaram, em que projetos e se foi a sessão principal ou subagente. Termina com sugestões: plugin ligado e pouco usado para desligar, projeto com uso frequente para entrar em `projetos` da lista. Não altera `settings.json` nem a lista; quem decide é o responsável.
4. **Desligar plugin pesado** continua manual, por `claude plugin disable <plugin> --scope user`, citado na skill. Plugin novo com MCP local entra na lista quando for desligado.
5. **Quando o Claude julgar necessário**: uma linha no `~/.claude/CLAUDE.md`, seção Processos e memória, diz que MCP local da lista `hooks/dados/mcp-sob-demanda.json` fica desligado e que, quando a tarefa precisar dele, mesmo sem o hook ter disparado, o Claude faz a mesma pergunta por modal (skill `mcp-sob-demanda`). A `description` da skill cita esse uso, para ela ser carregada nesse caso.

## Critérios de aceite

- Dado o Playwright desligado e uma sessão nova em `~/TCC`, quando o prompt é "resume o capítulo 2", então o hook não injeta nada.
- Dado o Playwright desligado, quando o prompt é "confere a tela de login com screenshot", então o hook injeta o contexto com a pergunta "Quer usar o Playwright nesta sessão?" e os comandos do fato 1.
- Dado uma sessão aberta em `~/dev/asten/super-app`, quando chega o primeiro prompt, então o hook injeta o contexto mesmo sem palavra-gatilho.
- Dado que o hook já injetou nesta sessão, quando outro prompt casa de novo, então não injeta outra vez.
- Dado que o Playwright MCP está rodando como filho da sessão, quando o prompt casa, então o hook não injeta nada.
- Dado JSON de lista inválido ou ausente, quando o hook roda, então sai 0 sem saída e não trava o prompt.
- Dado o Playwright desligado e um prompt sem palavra-gatilho fora dos projetos da lista, quando a tarefa passa a precisar de navegador, então o Claude pergunta por modal antes de usar (conferência manual numa sessão real; não verificável por teste automático).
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
- O campo `plugins` da fila do modo noite, que vira spec própria.

## Perguntas abertas

Nenhuma. As três foram respondidas em 17/12 (ver Pedido).
