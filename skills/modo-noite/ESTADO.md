# Estado da construção do modo noite

## 26/11/2026, tarde: spec 004 (noite leve)

Implementada pelo worker com TDD e revisada uma vez (code-reviewer, Opus): 6 achados e 3 baixos corrigidos com teste. Suíte: 298 testes verdes. `--validar` do PathWise: "fila válida".
- Sessões da noite em Sonnet, esforço medium; `availableModels` só Opus e Sonnet (Haiku pedido cai no Opus, medido); advisor desligado; revisão final sempre pede o code-reviewer no Opus; spec-writer não roda à noite.
- Teto de US$ 10 por sessão (`--max-budget-usd`); bater o teto conta como `continuar`; 2 noites seguidas no teto viram pendência.
- Compactação em 200 mil; skills e plugins que a noite não usa desligados no settings gerado por noite; início da sessão de 45,2 mil para 39,1 mil tokens (medido).
- Resumo da tarefa em `.noite/resumo-<N>.md` entre sessões.
- Hook global `noite-reservada.sh` nega escrever em `.noite/` fora da noite. Checklist da E1 em `.trabalho/` do PathWise, fora do git.
- Fila do PathWise sem `claude_args_extra` (tinha `--model opus`).

Não verificado numa noite real: tudo acima.

## 26/11/2026: spec 003 (sem laço, sem trem, sem parar no meio)

Diagnóstico da noite de 22 a 23/11 (cerca de US$ 200): laço de 97 sessões `ajustar #18`, trem que prendeu #20 e #19 atrás da #18, perguntas descobertas depois de horas de worker e contexto grande no Opus principal. A `SPEC-003-noite-enxuta.md` foi aprovada por modal e implementada em 3 fatias (worker, TDD) mais uma leva de correções da revisão final (code-reviewer, Opus, 5 achados altos e médios corrigidos com teste). Suíte: 263 testes verdes.

Feito também: limpeza única da `.noite/` do PathWise (111 itens; logs guardados a pedido do Gomes) e tetos da fila do PathWise em 90/150/3 (cópia anterior em `.noite/noite-fila-antes-tetos-20261126.json`). `noite.py --validar` responde "fila válida".

Recomendações baixas da revisão, não feitas: espera por limite de uso conta no teto de 4 sessões; o "pronto para merge" do `## Para você` não olha pendência aberta nem checks; PDF grande lido com `pages` é negado pelo hook. Não verificado numa noite real: hook de leitura, `--strict-mcp-config` e a limpeza automática.


## 19/11/2026: spec 002 (trem com pulo), depois da primeira noite real do PathWise

A primeira noite real (19/11, 00:02 a 03:29) fez só 3 de 12 fatias. Diagnóstico em `/home/gomes/dev/plataforma_financeiro/.noite/diagnostico-fila-20261119.md`: fila em cadeia linear (contorno de uma base mal escolhida pelo `noite.py`), pacotes em texto livre sem o `@better-auth/passkey`, fatias com regra em rascunho na fila e validador que não conferia nada disso.

A spec `SPEC-002-trem-com-pulo.md` (aprovada por modal em 19/11) vale por cima da `SPEC.md` nos pontos que toca: R-01 a R-12, critérios C1 a C18. Implementada pelo `worker` em 5 fatias e uma leva de correções da revisão final (`code-reviewer`, Opus). Testes novos em `testes/test_validador.py`, `test_trem.py`, `test_ajuste.py`, `test_pilha.py`, `test_divida.py` e `test_achados.py`.

### Handoff da sessão gomes-e2 (19/11, fim por teto de contexto)

**Feito:** spec 002 implementada e revisada. Suíte com 195 testes, só as 2 falhas antigas de `test_hooks`. `noite.py --validar ~/dev/plataforma_financeiro` respondeu "fila válida" com a fila montada pela sessão PathWise 1ae: #11 feita, #40, #29, #12, #13, #14, #15, #16, #17, #18. Sobras da noite de 19/11 em `.noite/arquivo/20261119-0002/`. Issues #29 e #12 reescritas, por decisão do Gomes: a #29 cria as tabelas de login, e a #12 apaga a migração antiga dela. Comentários nas #29, #12 e #13. Os PRs de doc #45, #46 e #47 foram mergeados na `staging` pela sessão `plataforma-financeiro-58`. `delete_branch_on_merge` ligado no repo.

**Aberto:**
1. **Conflito na spec:** a B63 da 002-8 põe `CONVITE_CHAVE` na #12, mas a T88, que a issue #29 lista, confere `CONVITE_CHAVE` no `env`. O comentário que deixei na #29 diz para pôr `CONVITE_CHAVE` na #29, para a T88 passar. O Gomes precisa decidir: (a) a T88 fica inteira na #29 e a B63 é corrigida (recomendado); ou (b) os casos (iii) e (iv) da T88 vão para a #12. Sem decisão, a noite pode virar pendência na #29.
2. **Validador:** rodar de novo depois de qualquer mudança na fila: `python3 ~/.claude/skills/modo-noite/noite.py --validar ~/dev/plataforma_financeiro`, fora do sandbox.
3. **Checkout principal desatualizado:** o checkout principal do PathWise está em `a0bc9c8`, atrás da `origin/staging`, com uma cópia não rastreada de `.claude/skills/pathwise-design-system/` que o #46 trouxe para o repo. Para dar `pull`, a cópia solta precisa sair antes. É o mesmo conteúdo.
4. **Falhas antigas de `test_hooks`:** atualizar o hash esperado depois de confirmar que a mudança no hook `time-de-agentes` foi intencional.

Falhas antigas e fora deste trabalho: `test_hooks.TestHooksGlobais.test_claude_noite_diferente_de_1_e_dia` e `test_dia_time_de_agentes_inalterado` comparam o hash da saída do hook global `time-de-agentes`, que mudou depois de 18/11. Atualizar o hash esperado depende de conferir se a mudança do hook foi intencional.

Atualizado em 18/11/2026, 11h50. Sessão encerrada a pedido do Gomes (uso em 80%).

## Pronto e verificado
- Skill, spec aprovada, orquestrador (`noite.py`), lançador (`noite`, link em `~/.local/bin/noite`), acompanhamento (`noite ver`), hooks da noite e `noite-settings.json`. Suíte com 125 testes verdes.
- Ajuste aprovado nos hooks globais `auto-handoff.sh` e `time-de-agentes.sh` (quietos quando `CLAUDE_NOITE=1`) e linha "Modo noite (18/11)" no CLAUDE.md global.
- `to-issues` agora pode ser chamada pelo modelo.
- Revisão final do `code-reviewer` (Opus) feita uma vez; os 12 achados de nível crítico, alto e médio foram corrigidos, cada um com o seu teste.

## Teste real em `gomesbeduardo/teste-noite` (privado, base `dev`)
Passaram:
- #1: execução, verificação, revisão no Opus e PR #4. Sem merge.
- #2: virou pendência P1. A trava recusou o `noite` com a P1 aberta (C10, nada mudou). Depois da resposta, a retomada (C5) devolveu a tarefa à fila, guardou o `noite.md` antigo em `.noite/` e a #2 ficou `feita`. A revisão no Fable rodou; o PR da #2 não chegou a abrir porque a noite foi parada.
- #3: troca de sessão com handoff (C4) funcionou várias vezes (sessões 3-1 a 3-12).
- Parada por SIGTERM: lock removido, "interrompida (SIGTERM)" no `noite.md`, nenhuma sessão sobrando.

Não verificados:
- C6 (limite de uso real) e a trava da tampa com o notebook fechado.
- A #3 até o fim, com a compactação no padrão.
- As instruções novas da SKILL (carregar `time-de-agentes` e `review-pr` explicitamente) e o formato destacado de `**Resposta:**` ainda não rodaram numa noite real.

## Achados da noite real, já corrigidos
- A revisão (`/pr-reviewer`) seguia as regras de compactação e handoff da tarefa. Agora os hooks são inertes com `NOITE_SESSAO=revisao`.
- `gh issue view N --comments` falha com erro de GraphQL; a SKILL agora usa `--json`.
- Fidelidade ao fluxo: só uma sessão carregou a `time-de-agentes`. A SKILL agora obriga.
- Cada sessão começa com cerca de 54 mil tokens só de instruções, skills e ferramentas.

## Próxima rodada: independente do projeto (pedido do Gomes, 18/11, decidido por modal)

Pedido literal: "sobe essa skill para o repo e atualiza tudo para que ela funcione independente do projeto, e que ela chame as skills necessárias sempre. E cada projeto tem sua forma de trabalho, então ela deve entender cada um. Tenho uma skill pra isso."

Decisões:
- A forma de trabalho de cada projeto vem da skill `project-onboarding`. O `/modo-noite preparar` lê o `CLAUDE.local.md` e o AGENTS.md ou CLAUDE.md do projeto. Se o onboarding não existir ou estiver velho, roda a `project-onboarding` antes.
  - Desse material saem: a branch base, os comandos de verificação, as áreas sensíveis, o fluxo de PR/MR, o rastreador de issues, o arquivo de estado e as skills do projeto.
  - Isso fica gravado na fila (por exemplo, um bloco `projeto` com o que o `executar` e o `publicar` precisam saber), para as sessões da noite não dependerem de nada do PathWise.
- Incluir GitLab agora: a noite escolhe `gh` ou `glab` pela skill `forja` e pelo remoto. A fila aponta para issue do GitHub ou do GitLab, e "PR" vira "MR". Isso mexe no `noite.py` (push, publicar e verificação de issue), no SKILL.md e nos testes (`glab` falso).
- Carregar sempre as skills necessárias:
  - `preparar`: `forja`, `project-onboarding` (quando for preciso) e `to-issues`;
  - `executar`: `time-de-agentes` e as skills do projeto que o onboarding listar;
  - `publicar`: `review-pr` e `forja`.
- Quando: depois das 13h30. A rodada começa por atualizar a SPEC.md (com nova aprovação do Gomes), depois os workers com TDD e por fim uma noite de teste no `teste-noite`.
- A skill já está no repo `gomesbeduardo/Claude-Skills`: o `~/.claude` é esse repo, e o `versiona-claude.sh` faz o push.

## Próximo passo
1. Rodar mais uma noite curta no `teste-noite` para ver a #3 terminar com a compactação normal, a #2 abrir o PR e as sessões carregarem as skills.
2. Fechar a tampa por 2 a 3 minutos durante essa noite e conferir o `journalctl`.
3. Depois, `/modo-noite preparar` no PathWise.

Baixos que ficaram como recomendação: lock com PID reaproveitado após reboot; título `###` dentro de uma resposta; commit `wip` com `--no-verify`.
