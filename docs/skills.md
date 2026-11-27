# Skills

Tudo o que está em `skills/` é uma pasta com um `SKILL.md`. O Claude Code lista cada skill pela
descrição e a carrega quando o pedido combina com ela; também dá para chamar pelo nome, com
`/<nome>`. Toda leitura e edição de skill acontece aqui, em `~/.claude/skills`. Skill de terceiro
que eu altero segue as regras de [SOURCES.md](../skills/SOURCES.md). Voltar ao
[README](../README.md).

## Próprias: processo de desenvolvimento

| Skill | Quando usar | Como |
|---|---|---|
| [`time-de-agentes`](../skills/time-de-agentes/SKILL.md) | Qualquer desenvolvimento: feature, fatia, correção, refatoração, "continuar de onde paramos". | Carregada sozinha (o hook `time-de-agentes.sh` lembra). Define papéis, fluxo, briefs, revisões, pre-mortem e sessões. Resumo em [fluxo.md](fluxo.md). |
| [`write-spec`](../skills/write-spec/SKILL.md) | Escrever, revisar ou auditar uma spec. | `/write-spec`. Modelo em `modelo.md`, casos de teste da skill em `evals.md`, lacunas encontradas depois em `feedback.md`. |
| [`principios-de-codigo`](../skills/principios-de-codigo/SKILL.md) | Implementar, refatorar ou revisar código. | Carregada pelo `worker` e pelo `code-reviewer` no cabeçalho. Critério para criar abstração, ordem de prioridade entre princípios, código defensivo demais, PATCH e "nunca simular sucesso". |
| [`modo-noite`](../skills/modo-noite/SKILL.md) | Deixar tarefas rodando sem supervisão. | `/modo-noite preparar` de dia; `noite` no terminal à noite. Specs da própria skill em `SPEC*.md`, testes em `testes/`. |

## Próprias: revisão, PR/MR e forja

| Skill | Quando usar | Como |
|---|---|---|
| [`pr-reviewer`](../skills/pr-reviewer/SKILL.md) | Revisão final independente de um PR/MR com código. | `/pr-reviewer <branch, !N, #N ou URL>`, de preferência numa sessão nova. Rubrica de gravidade e confiança em `rubrica.md`, diferenças entre GitHub e GitLab em `forjas.md`. |
| [`review-pr`](../skills/review-pr/SKILL.md) | Antes de abrir qualquer PR/MR, ou quando pergunto "posso mergear?". | `/review-pr`. Pede a revisão final, trata os achados, monta o corpo no padrão de empresa (título em Conventional Commits, seções, veredito, selos) e abre o PR/MR. |
| [`forja`](../skills/forja/SKILL.md) | Antes de qualquer comando de GitHub ou GitLab. | Escolhe `gh` ou `glab` pela origem do repo e traduz o comando (PR vira MR no GitLab). |
| [`cleanup-merged-local`](../skills/cleanup-merged-local/SKILL.md) | Depois de confirmar um merge, ou quando sobram worktrees e branches antigas. | `/cleanup-merged-local`. Remove só o que já foi mergeado. |

## Próprias: projetos

| Skill | Quando usar | Como |
|---|---|---|
| [`project-init`](../skills/project-init/SKILL.md) | Começar um projeto do zero. | `/project-init`. Grill de descoberta, recomendação de toggles (auth, infra, testes, CI, ferramentas de agente) e geração da doc do projeto (`AGENTS.md`, `docs/agents/*.md`, `CLAUDE.md`, checklist, ADR de início) por `generate.mjs`, conferida por `validate.mjs`. Veio do repositório do Matheus Gomes e evolui aqui. |
| [`project-onboarding`](../skills/project-onboarding/SKILL.md) | Entrar num projeto que já existe. | `/project-onboarding`. Explorers investigam código, histórico, forja e Jira/Confluence; o resultado vira hipóteses com prova para eu marcar e um `CLAUDE.local.md`, com as restrições de execução do time. Nada vai para o remoto. |

## Próprias: medição

| Skill | Quando usar | Como |
|---|---|---|
| [`medir-tokens`](../skills/medir-tokens/SKILL.md) | Saber quanto o time de agentes gastou num período e se a economia funcionou. | `python3 -I ~/.claude/skills/medir-tokens/medir.py` (últimos 7 dias), com `--desde`, `--ate` e `--projeto`. Um timer do systemd roda o relatório toda segunda às 9h07 e grava em `~/.local/share/claude-notas/medicoes/`. |

## De terceiros

As skills de Matt Pocock (`tdd`, `grilling`, `to-issues`, `diagnosing-bugs`, `codebase-design` e
outras) e as do Higgsfield foram instaladas por `npx skills` em `~/.agents/skills` e copiadas para
cá em 27/11/2026. A tabela completa, com origem, hash e quais foram alteradas, está em
[SOURCES.md](../skills/SOURCES.md). Também vêm de fora:

| Skill | Origem | Para que serve |
|---|---|---|
| [`stop-slop`](../skills/stop-slop/SKILL.md) | Hardik Pandya | Tira os vícios de texto de IA. Todo texto que alguém vai ler (README, PR, doc, mensagem) passa por ela. |
| [`web-design-guidelines`](../skills/web-design-guidelines/SKILL.md) | Vercel | Revisa código de interface contra as Web Interface Guidelines. O hook `guidelines-ui.sh` lembra de rodá-la antes de PR/MR que mexe em tela. |
| [`graphify`](../skills/graphify/SKILL.md) | Pacote graphify | Transforma código, docs ou mídia num grafo de conhecimento consultável. `/graphify`. |

As mais usadas no fluxo: `tdd` (o `worker` segue quando o projeto não tem skill de TDD própria),
`grilling` (questionamento antes da spec), `to-issues` (quebra um plano em issues), `diagnosing-bugs`
(laço de diagnóstico de bug difícil) e `research` (pesquisa em fonte primária gravada em Markdown).

## Pasta `.trash/`

Lixeira de skills removidas pelo app, com cópias antigas de skills da Anthropic. Não é carregada
pelo Claude Code.
