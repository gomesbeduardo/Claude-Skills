# Procedência das skills de terceiros

Esta tabela registra de onde veio cada skill que não é minha: o repositório de origem, o caminho
dentro dele e o hash da pasta no momento da instalação. Os dados vêm de `~/.agents/.skill-lock.json`,
gravado pelo instalador (`npx skills`). Levantamento de 27/11/2026.

## Regras

- Skill de terceiro é atualizada numa tarefa própria, nunca no meio de outra, e a linha dela aqui é
  atualizada no mesmo commit.
- Não reformate skill de terceiro. Mudança local fica pequena, para a próxima atualização não virar
  conflito, e a skill passa a constar como "alterada localmente".
- Skill que eu reescrevi por inteiro deixa de ser de terceiro: sai daqui e vira skill minha.
- A coluna "No repo" diz se a skill tem cópia real em `~/.claude/skills/` e está ativa no Claude
  Code: "sim" foi convertida de link para cópia em 27/11, "cópia" já era cópia antes. As marcadas
  "não" ficam só em `~/.agents/skills/`, para o Codex e outros agentes; para usar uma delas aqui,
  copie a pasta e mude a linha.
- A cópia em `~/.agents/skills/` não é mais a fonte para o Claude Code. Edição de skill vai sempre
  em `~/.claude/skills/`.

## Skills copiadas para este repo

| Skill | Origem | Base copiada | Observação |
|---|---|---|---|
| `project-init` | `mthbgomes/skills`, pasta `project-init` | commit `fb32954` (merge do PR #2) mais as minhas alterações locais | Copiada em 27/11 de `~/.agents/skills-mthbgomes`. Daqui em diante evolui só aqui; mudança da origem entra numa tarefa própria, comparando com `git diff` contra o repositório do Matheus. Em 14/12/2026 a tabela de toggles do `SETUP-CHECKLIST.md` passou a exigir pergunta ao responsável por modal antes de qualquer instalação (alterada localmente). |

## Skills instaladas

Removidas em 14/12/2026: `qa`, `request-refactor-plan` e `design-an-interface`.

| Skill | Origem | Caminho na origem | Hash da pasta | Atualizada em | Estado | No repo |
|---|---|---|---|---|---|---|
| `ask-matt` | mattpocock/skills | `skills/engineering/ask-matt/SKILL.md` | `d08beb9425` | 2026-07-05 | igual à origem | não |
| `claude-handoff` | mattpocock/skills | `skills/in-progress/claude-handoff/SKILL.md` | `4da139722c` | 2026-07-05 | igual à origem | sim |
| `smell-review` | mattpocock/skills (`code-review`) | `skills/engineering/code-review/SKILL.md` | `9df6fdac9c` | 2026-07-05 | **alterada localmente**: renomeada de `code-review` para não colidir com o `/code-review` embutido; usa o `code-reviewer` no lugar do `general-purpose`; travada (`disable-model-invocation`) | sim |
| `codebase-design` | mattpocock/skills | `skills/engineering/codebase-design/SKILL.md` | `c5dfc023e5` | 2026-07-05 | igual à origem | sim |
| `diagnosing-bugs` | mattpocock/skills | `skills/engineering/diagnosing-bugs/SKILL.md` | `0ecacff09e` | 2026-07-05 | igual à origem | sim |
| `domain-modeling` | mattpocock/skills | `skills/engineering/domain-modeling/SKILL.md` | `028a0e44b2` | 2026-07-05 | igual à origem | sim |
| `edit-article` | mattpocock/skills | `skills/personal/edit-article/SKILL.md` | `d3e748a6f0` | 2026-07-05 | igual à origem | não |
| `git-guardrails-claude-code` | mattpocock/skills | `skills/misc/git-guardrails-claude-code/SKILL.md` | `f02ae7c2de` | 2026-07-05 | igual à origem | sim |
| `grill-me` | mattpocock/skills | `skills/productivity/grill-me/SKILL.md` | `8320e7b87f` | 2026-07-05 | igual à origem | não |
| `grill-with-docs` | mattpocock/skills | `skills/engineering/grill-with-docs/SKILL.md` | `21adba95de` | 2026-07-05 | igual à origem | sim |
| `grilling` | mattpocock/skills | `skills/productivity/grilling/SKILL.md` | `8b14ca9747` | 2026-07-05 | igual à origem | sim |
| `handoff` | mattpocock/skills | `skills/productivity/handoff/SKILL.md` | `aa82ffd61d` | 2026-07-05 | igual à origem | não |
| `higgsfield-brandkit` | higgsfield-ai/skills | `higgsfield-brandkit/SKILL.md` | `6b8210a422` | 2026-10-08 | **alterada localmente** | cópia |
| `higgsfield-generate` | higgsfield-ai/skills | `higgsfield-generate/SKILL.md` | `b35838df5d` | 2026-10-08 | **alterada localmente** | cópia |
| `implement` | mattpocock/skills | `skills/engineering/implement/SKILL.md` | `f14d5f71ea` | 2026-07-05 | igual à origem | não |
| `improve-codebase-architecture` | mattpocock/skills | `skills/engineering/improve-codebase-architecture/SKILL.md` | `e5beae4847` | 2026-07-05 | **alterada localmente**: o passo 1 chama o `mapper` no lugar do `Explore`, que só localiza | sim |
| `loop-me` | mattpocock/skills | `skills/in-progress/loop-me/SKILL.md` | `1cec9deaf4` | 2026-07-05 | igual à origem | não |
| `migrate-to-shoehorn` | mattpocock/skills | `skills/misc/migrate-to-shoehorn/SKILL.md` | `ad722b79be` | 2026-07-05 | igual à origem | não |
| `obsidian-vault` | mattpocock/skills | `skills/personal/obsidian-vault/SKILL.md` | `1e814d168a` | 2026-07-05 | igual à origem | não |
| `prototype` | mattpocock/skills | `skills/engineering/prototype/SKILL.md` | `046ef7c3aa` | 2026-07-05 | igual à origem | sim |
| `research` | mattpocock/skills | `skills/engineering/research/SKILL.md` | `06c848c1a1` | 2026-07-05 | igual à origem | sim |
| `resolving-merge-conflicts` | mattpocock/skills | `skills/engineering/resolving-merge-conflicts/SKILL.md` | `b601c90446` | 2026-07-05 | igual à origem | sim |
| `scaffold-exercises` | mattpocock/skills | `skills/misc/scaffold-exercises/SKILL.md` | `ef19ca90ec` | 2026-07-05 | igual à origem | não |
| `setup-matt-pocock-skills` | mattpocock/skills | `skills/engineering/setup-matt-pocock-skills/SKILL.md` | `720ff07c57` | 2026-07-05 | igual à origem, travada (`disable-model-invocation`) | sim |
| `setup-pre-commit` | mattpocock/skills | `skills/misc/setup-pre-commit/SKILL.md` | `5e6e9301b4` | 2026-07-05 | igual à origem | sim |
| `tdd` | mattpocock/skills | `skills/engineering/tdd/SKILL.md` | `57e1bee887` | 2026-07-05 | igual à origem | sim |
| `teach` | mattpocock/skills | `skills/productivity/teach/SKILL.md` | `3b6a4245e2` | 2026-07-05 | igual à origem | não |
| `to-issues` | mattpocock/skills | `skills/engineering/to-issues/SKILL.md` | `8d7393a412` | 2026-07-05 | **alterada localmente** | sim |
| `to-prd` | mattpocock/skills | `skills/engineering/to-prd/SKILL.md` | `d74909eec8` | 2026-07-05 | igual à origem, travada (`disable-model-invocation`) | sim |
| `triage` | mattpocock/skills | `skills/engineering/triage/SKILL.md` | `3e7a491519` | 2026-07-05 | **alterada localmente** | sim |
| `ubiquitous-language` | mattpocock/skills | `skills/deprecated/ubiquitous-language/SKILL.md` | `483fe10b01` | 2026-07-05 | igual à origem | não |
| `wayfinder` | mattpocock/skills | `skills/in-progress/wayfinder/SKILL.md` | `ff40024dcc` | 2026-07-05 | igual à origem | sim |
| `wizard` | mattpocock/skills | `skills/in-progress/wizard/SKILL.md` | `651aef4624` | 2026-07-05 | igual à origem | não |
| `writing-beats` | mattpocock/skills | `skills/in-progress/writing-beats/SKILL.md` | `28c4a84a44` | 2026-07-05 | igual à origem | não |
| `writing-fragments` | mattpocock/skills | `skills/in-progress/writing-fragments/SKILL.md` | `ae1380aef2` | 2026-07-05 | igual à origem | não |
| `writing-great-skills` | mattpocock/skills | `skills/productivity/writing-great-skills/SKILL.md` | `0875ef784d` | 2026-07-05 | igual à origem | não |
| `writing-shape` | mattpocock/skills | `skills/in-progress/writing-shape/SKILL.md` | `2ca73419c5` | 2026-07-05 | igual à origem | não |

## Outras origens

Instaladas à mão, fora do `npx skills`, sem hash de origem registrado:

| Skill | Origem | Observação |
|---|---|---|
| `stop-slop` | Hardik Pandya (hvpandya.com), segundo o `metadata` da skill | Entrou em 09/11/2026. Em 03/12/2026 ganhou a conferência de preservação (números, nomes, negações) e o padrão de resumo repetido e fecho moralista, ideia do theclaymethod/unslop (MIT), issue #9. |
| `web-design-guidelines` | Vercel, segundo o `metadata` da skill | Busca as diretrizes atualizadas na URL de origem a cada uso. |
| `graphify` | Pacote graphify | Instalada pelo próprio graphify. |
| `cleanup-merged-local` | Copiada do projeto `lms-centraleng-v2` em 16/10/2026 e adaptada para GitHub e GitLab | Hoje é minha. |

## Skills próprias

Skills escritas por mim, sem origem de terceiro nas tabelas acima.

| Skill | O que faz |
|---|---|
| `auditoria-seguranca` | Auditoria de segurança do repositório inteiro, por área, com um `revisor-seguranca` por área e uma issue por achado confirmado; roda em sessão nova. |
| `cleanup-merged-local` | Remove worktrees e branches locais de PRs/MRs já mergeados, no GitHub (`gh`) ou no GitLab (`glab`). |
| `forja` | Tabela de equivalência entre `gh` e `glab`; a sessão principal delega o comando ao agente `forja`. |
| `fundamentos-de-design` | Regras de raio, cor, tipografia, espaçamento, sombra, interação e movimento para criar e revisar telas. |
| `mcp-sob-demanda` | Liga plugin com MCP local pesado só na sessão que precisa e mostra o padrão de uso dos MCPs por projeto e agente. |
| `medir-tokens` | Mede o gasto de tokens do time de agentes num período e compara com a linha de base de outubro. |
| `modo-noite` | Roda tarefas da fila sem supervisão, uma sessão por tarefa, e anota em `docs/noite.md` o que depende do responsável. |
| `pr-reviewer` | Revisão final independente de PR/MR com código, pelo `code-reviewer` no Opus ou, em alto risco, no Fable. |
| `principios-de-codigo` | Critério para criar abstração, prioridade entre SOLID, KISS, DRY e YAGNI, e semântica de PATCH. |
| `project-onboarding` | Onboarding técnico num projeto existente, com hipóteses e prova para o responsável validar. |
| `review-pr` | Fluxo antes de abrir o PR/MR: revisão final, achados por gravidade, revisão de segurança e abertura pelo agente `forja`. |
| `time-de-agentes` | Processo do time de agentes para desenvolver feature, fatia, correção ou refatoração. |
| `write-spec` | Padrão da spec como contrato de comportamento e escopo, com critérios verificáveis e auditoria antes de entregar. |

## Origens da skill `fundamentos-de-design`

Fontes consultadas para os arquivos da skill (`~/.claude/skills/fundamentos-de-design/`). Nenhuma foi copiada: os arquivos são texto meu, com a origem citada. Levantamento de 03/12/2026.

| Origem | Usada em | Observação |
|---|---|---|
| Referências do `impeccable` (`typeset.md`, `layout.md`, `adapt.md`, `animate.md`, `craft-floor.md`, `harden.md`) | `tipografia-e-espaco.md`, `interacao.md`, `movimento.md` | Skill de terceiro já instalada; regras tomadas como entrada, com os conflitos resolvidos nas decisões de 03/12 (`docs/proposta-skills-no-fluxo.md`). |
| Pesquisa de design de 30/11/2026 (`docs/pesquisa-design-2026-11-30.md`) | `raio.md`, `cor.md`, `tipografia-e-espaco.md`, `sombra.md` | 44 regras aprovadas; fontes primárias listadas no fim de cada arquivo. |
| Pesquisa de movimento de 03/12/2026 (`docs/pesquisa-movimento-2026-12-03.md`) | `movimento.md`, `interacao.md` | Valores de Sonner, Vaul, cmdk e Radix lidos no código dos repositórios. |
| Emil Kowalski (emilkowal.ski e repositório de skills) | `movimento.md`, `interacao.md` | Dicas de animação e tooltip; opinião de autor, marcada como tal nos arquivos. |
| `raunofreiberg/interfaces` | `interacao.md`, `movimento.md` | 56 regras de interface; heurísticas de designer. |
| `vercel-labs/web-interface-guidelines` | `interacao.md`, `tipografia-e-espaco.md` | Diretrizes de código para interface web. |
| Sonner, Vaul e cmdk (`emilkowalski/sonner`, `emilkowalski/vaul`, `pacocoursey/cmdk`) | `interacao.md` | Comportamento de toast, drawer e busca em lista, lido no código. |
| Design systems (Material, Apple HIG, Carbon, Primer, Polaris, Radix, Fluent, GOV.UK, USWDS) | `cor.md`, `sombra.md`, `interacao.md`, `movimento.md` | Valores de fundo escuro, estado desabilitado e durações; cada arquivo diz o que foi aberto e o que ficou sem conferir. |
| Reels de 12/12/2026 (@ariakitjs, @cielowebdesign, @arjay_the_dev, @volkan.js, @diego.a.does, @murphmaxxing, @charles.unemployed, @bendoescareer) | `interacao.md`, `cor.md`, `movimento.md`, `vocabulario.md` | Notas e cruzamento em `~/dev/time-de-agentes-evolucao/pesquisa-painel-2026-12-09/` (`r4-reels-direct.md`, `r4-cruzamento-reels-skill.md`). Força marcada em cada regra; a ressalva do violeta é opinião. |
| Reels de @teseria.dev (barra de busca) e @charles.unemployed (vocabulário) | `interacao.md`, `vocabulario.md` | Resumos em `docs/reels-2026-12-03.md` e `docs/proposta-skills-no-fluxo.md`. |

## Como conferir o estado

"Igual à origem" quer dizer que o hash de árvore git da pasta em `~/.agents/skills/<skill>` bate
com o `skillFolderHash` do lock. Para refazer a conta de uma skill: copiar a pasta para um diretório
temporário com `git init`, rodar `git add` nela e `git write-tree --prefix=<pasta>/`, e comparar com
o lock. Hash diferente quer dizer edição local (ou instalação incompleta).
