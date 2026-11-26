# Spec 004 do modo noite: noite mais leve e `.noite/` só da noite

Status: aprovada pelo Gomes em 26/11/2026, por modal. Vale por cima da `SPEC.md`, da SPEC-002 e da SPEC-003 nos pontos que toca.

## Pedido literal

"Da mais uma verificada de veja se da pra enxutar mais e deixar a noite ainda mais leve. Talvez barrar alguns modelos? Busca na internet algo que ajude também"

"Ah, e tira a regra que grava handoffs só no noite, tudo está indo pra lá sem motivo aparente. Todo tipo de doc e decisão..."

Decisões por modal em 26/11:
- Sessão principal da noite: Sonnet.
- Modelos à noite: só Opus e Sonnet, sem advisor.
- CLAUDE.md e AGENTS.md: "Mantem o CLAUDE md e AGENTS md"; procurar o que mais a noite aproveitaria.
- Teto de gasto: US$ 10 por sessão.
- Checklist da E1: vai para `docs/`, no git.
- Trava: hook que nega escrever em `.noite/` fora do modo noite.

## Problema

Medido na noite de 22 a 23/11 e em sessões de teste de 26/11:
1. O Opus da sessão principal custou US$ 130 de US$ 177 (73%).
2. A sessão chegou a 362 mil tokens de contexto porque a config global compacta só em 400 mil (`autoCompactWindow`).
3. O início de cada sessão tem 45,2 mil tokens. Dos itens que dá para cortar sem tirar o CLAUDE.md: lista de skills 4,7 mil, instruções de git embutidas 0,8 mil, agentes Explore e Plan 0,4 mil.
4. O `worker` começa com 49 mil tokens; 59% do que entra no contexto dele é arquivo lido inteiro com `cat` ou `sed -n`, e só 13% é saída de teste.
5. Cada sessão nova da mesma tarefa relê issue e spec do zero.
6. Sessões de dia gravam planos, pesquisas, prints, revisões e o checklist da E1 em `.noite/`. A causa é o `.noite/CHECKLIST.md`, que chama `.noite/checklist-e1.html` de fonte única do Claude e do Codex, e o `ESTADO-SESSAO.md`, que aponta handoff e checklist para lá.

Fontes da pesquisa (26/11): code.claude.com/docs (model-config, settings, env-vars, costs, prompt-caching, headless, hooks, sub-agents, advisor) e anthropic.com/engineering/effective-harnesses-for-long-running-agents.

## Regras

**R-01. Sonnet na sessão principal.** Toda sessão aberta pelo `noite.py` (`executar`, `ajustar`, `/pr-reviewer`, `publicar`) roda com `--model sonnet --effort medium`, escolhidos pelo `noite.py`. O validador recusa `--model`, `--effort` e `--advisor` em `claude_args_extra`. A revisão final continua no Opus pelo `revisor_opus` (o `code-reviewer` é chamado com `model: opus`).

**R-02. Só Opus e Sonnet, sem advisor.** O `noite-settings.json` tem `availableModels: ["opus", "sonnet"]`, e as sessões rodam com `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`. O `noite.py` não passa mais `--advisor`; o campo `advisor_fable` da fila é ignorado e o validador avisa que ele não tem efeito.

**R-03. Teto de gasto por sessão.** Campo `teto_usd_sessao` da fila, padrão 10, passado como `--max-budget-usd`. Sessão que termina com o subtipo `error_max_budget_usd` conta como `continuar`: o `noite.py` faz o commit `wip`, anota "#N parou no teto de US$ 10 da sessão" e a próxima sessão da tarefa continua dali. Conta no teto de 4 sessões da SPEC-003 e não conta como tentativa falha. O validador recusa valor acima de 10 sem `motivo_tetos`.

**R-04. Compactação em 200 mil.** As sessões rodam com `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000`, que vale também para os subagentes. O hook de compactação da noite continua mandando o handoff na 2ª compactação.

**R-05. Início de sessão menor, mantendo CLAUDE.md e AGENTS.md.**
- `noite-settings.json` tem `skillOverrides` com `"off"` para toda skill que a noite não usa. Ficam ligadas só: `modo-noite`, `time-de-agentes`, `review-pr`, `pr-reviewer`, `forja`, `tdd`, `stop-slop` e as skills do projeto (`.claude/skills/` do repositório). A lista de skills desligadas é gerada pelo `noite.py` a partir das pastas de skills, no começo da noite, e gravada num settings da noite em `.noite/noites/<id>/`.
- As sessões rodam com `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1` e `CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS=1`. O segundo também tira o retrato do git do início, para o começo das sessões da noite ficar igual e o cache ser reaproveitado entre elas.

**R-06. Resumo da tarefa entre sessões.** A primeira sessão `executar` de uma tarefa grava `.noite/resumo-<N>.md`: critérios de aceite com o ID de cada teste, trechos da spec que valem (citados, com arquivo e linha), arquivos que a fatia toca e decisões das `respostas`. As sessões seguintes da tarefa, nesta e em outras noites, leem o resumo e o handoff em vez de reler issue e spec inteiras; voltam à spec só pelo trecho que o resumo cita. Antes de trabalho novo, a sessão roda os testes de aceite já escritos (só os IDs da tarefa) para ver o que ficou quebrado. A limpeza da SPEC-003 R-11 apaga o resumo junto com o handoff.

**R-07. Brief do worker com o trecho.** O SKILL.md manda o brief do `worker` trazer o caminho e o intervalo de linhas de cada arquivo que ele vai mexer, tirados do resumo ou do `explorer`, para o worker não ler arquivo inteiro.

**R-08. `.noite/` só da noite.**
- Um hook `PreToolUse` global, em `~/.claude/hooks/noite-reservada.sh` e registrado em `~/.claude/settings.json` com matcher `Write|Edit|NotebookEdit`, nega escrever em qualquer caminho com `/.noite/` quando `CLAUDE_NOITE` não é `1`. Mensagem: "a pasta .noite/ é só do modo noite. Handoff de dia vai no ESTADO-SESSAO.md, rascunho no scratchpad da sessão e documento em docs/." Bash não é coberto (falha aberta).
- O CLAUDE.md global ganha, na seção Modo noite, uma linha com a mesma regra. O `AGENTS.md` do PathWise ganha a mesma linha, para o Codex.
- O checklist da E1 sai de `.noite/` para `docs/checklist-e1.html`, com o guia `.noite/CHECKLIST.md` virando `docs/checklist-e1.md` e os caminhos corrigidos. O `ESTADO-SESSAO.md` aponta para o lugar novo. Isso vai num PR só de doc no PathWise, sem revisor. As cópias em `.noite/` saem depois do merge.

## Critérios de aceite

- **C1 (R-01).** O `argv` de cada tipo de sessão tem `--model sonnet` e `--effort medium`; a fila com `claude_args_extra: ["--model", "opus"]` é recusada com "claude_args_extra não pode escolher modelo, esforço ou advisor".
- **C2 (R-02).** Numa sessão real curta com o settings da noite e `--model haiku`, o evento `system/init` mostra um modelo que não é Haiku. Conferência manual registrada no relatório do worker.
- **C3 (R-02).** O ambiente das sessões tem `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1` e o `argv` não tem `--advisor`, mesmo com `advisor_fable: true`.
- **C4 (R-03).** Com o `claude` falso devolvendo o subtipo `error_max_budget_usd`, a tarefa fica `pendente`, não ganha tentativa, ganha commit `wip`, o `noite.md` tem "#N parou no teto de US$ 10 da sessão" e a sessão seguinte abre. O `argv` tem `--max-budget-usd 10`.
- **C5 (R-04, R-05).** O ambiente das sessões tem `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200000`, `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1` e `CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS=1`.
- **C6 (R-05).** Com pastas falsas de skills (`graphify`, `impeccable`, `forja`, `tdd`) e uma skill de projeto, o settings gerado da noite tem `"off"` para `graphify` e `impeccable` e nada para `forja`, `tdd` e a do projeto; os hooks e permissões do `noite-settings.json` continuam nele.
- **C7 (R-05).** Medição real: uma sessão `claude -p` curta com o settings gerado começa com menos de 41 mil tokens (hoje 45,2 mil). Número registrado no relatório.
- **C8 (R-06).** O SKILL.md tem o passo do resumo e a ordem de leitura nova; a limpeza apaga `resumo-<N>.md` de tarefa `feita` ou fora da fila, e guarda o de tarefa aberta.
- **C9 (R-08).** O hook nega `Write` em `/x/.noite/a.md` sem `CLAUDE_NOITE`, deixa passar com `CLAUDE_NOITE=1`, deixa passar `Write` em `/x/docs/a.md` e deixa passar payload ilegível.
- **C10 (R-08).** PR de doc aberto no PathWise com `docs/checklist-e1.html`, `docs/checklist-e1.md` e o `ESTADO-SESSAO.md` apontando para lá; nenhuma referência a `.noite/checklist` fora da skill do modo noite.
- **C11.** A suíte da skill continua verde.

## Testes de aceite

Em `testes/test_004.py`, com os falsos de sempre: T1 (C1), T3 (C3), T4 (C4), T5 (C5), T6 (C6), T8 (limpeza do C8). O hook do R-08 ganha teste próprio com payloads fixos (C9). C2 e C7 são medições reais feitas pelo worker fora do sandbox; C10 é conferido pela sessão principal no PR.

## Fora do escopo

- Tirar o CLAUDE.md ou o AGENTS.md das sessões da noite.
- `--bare` (desliga os hooks da noite) e `--resume` no lugar de sessão nova.
- Hook que corta saída de teste (só 13% do contexto do worker).
- Cache de 1 hora para subagentes.
- Trocar o modelo do `worker` ou o modelo de dia.

## Perguntas respondidas (26/11)

1. Teto de gasto (R-03): US$ 10 vale para todo tipo de sessão, inclusive a revisão final e o `publicar`.
2. Teto de gasto seguido (26/11, depois da revisão final): tarefa que bate o teto de US$ em todas as sessões que rodou, em 2 noites seguidas, vira pendência ("dividir a tarefa ou subir `teto_usd_sessao`?") e para até a resposta. Uma sessão abaixo do teto zera a contagem.

## Notas da revisão final (26/11)

- Skills embutidas do Claude Code (`simplify`, `loop`, `schedule`, `claude-api` e outras) ficam ligadas à noite: não há lista confiável delas para o `noite.py` desligar, e o C7 foi atingido sem isso (39,1 mil tokens).
- Skills de plugin saem por `enabledPlugins: false` no settings da noite, porque o `skillOverrides` não as alcança (medido em sessão real).
- Com o Fable barrado (R-02), a noite não roda o `spec-writer`: spec de regra, cálculo ou modelo de dados vira pendência e se resolve no `preparar`. A revisão final pede sempre o `code-reviewer` no Opus, com ou sem `revisor_opus`.
- Checklist da E1 (26/11, pedido do Gomes depois da aprovação: "Tira necessidade de tudo isso para o checklist"): fica em `.trabalho/checklist-e1.html` no checkout principal, fora do git, editado na hora sem branch nem PR. Substitui o `docs/` da R-08; o PR de doc leva só a regra da `.noite/` no AGENTS.md e o apontamento no ESTADO-SESSAO.md.
