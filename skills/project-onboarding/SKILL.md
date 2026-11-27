---
name: project-onboarding
description: Onboarding técnico num projeto que já existe e que o responsável ainda não conhece. Investiga código, histórico git, GitLab/GitHub (MRs, revisões, CI, wiki) e, em projeto da empresa, Jira/Confluence, com subagentes explorer; escreve hipóteses com prova para o responsável validar no arquivo e consolida um CLAUDE.local.md alinhado ao arquivo de instrução que o time versiona (AGENTS.md ou CLAUDE.md). Tudo local, nada vai para o remoto. Use com /project-onboarding, "entrei num projeto", "aprende esse repo", "onboarding no projeto", ou para atualizar um onboarding já feito. Projeto novo, do zero, é da skill project-init.
---

# project-onboarding

O responsável entrou num projeto que roda há tempo, com time próprio e, em geral, com Codex
(`AGENTS.md`). Ele não sabe as regras de negócio, as armadilhas nem o fluxo do time. A skill
levanta o que dá para provar, separa fato de inferência e devolve duas coisas: o que o Claude
precisa para trabalhar ali e um guia para o responsável aprender o projeto.

## Regras fixas

1. **Nada vai para o remoto.** Sem commit, push, comentário em MR, issue ou página. GitLab,
   GitHub, Jira e Confluence são só leitura. Todo arquivo que a skill grava entra em
   `.git/info/exclude` (a lista de ignorados local do git, que não é versionada).
2. **A fonte dos fatos compartilhados é o arquivo de instrução que o time versiona** (a "fonte",
   definida no Passo 0: `AGENTS.md`, `CLAUDE.md` ou nenhum). O `CLAUDE.local.md` só acrescenta o
   que é do Claude. A skill nunca edita a fonte: o que falta nela vira
   `.claude/onboarding/<fonte>.patch`, que o responsável leva ao time.
3. **Sem prova, não entra.** Toda afirmação traz arquivo:linha, SHA, link de MR, de pipeline ou
   de página. O que não tem prova vai para "Lacunas" ou para as perguntas ao time.
4. **Hipótese só vira regra depois que o responsável marca.** Antes disso, nada no guia vale
   como instrução para o Claude, e o `.claude/time-de-agentes.json` não é criado.
5. **Segredo não é copiado.** De `.env`, variável de CI ou config, a skill registra o nome da
   variável e onde ela é lida, nunca o valor.
6. **Volume nos explorers.** A sessão principal não lê o código para mapear: despacha, cruza e
   escreve.
7. **Arquivo versionado nunca é sobrescrito.** Se o repo já versiona algo que a skill geraria
   (`.claude/time-de-agentes.json`, `CLAUDE.md`), a proposta vira `.claude/onboarding/<arquivo>.patch`
   e o responsável decide. `.git/info/exclude` só recebe caminhos que o git não rastreia.
8. **`gh` e `glab` rodam sozinhos.** Só a chamada pura (`gh api ...`, `glab mr list ...`) sai do
   sandbox e lê a credencial do keyring (`sandbox.excludedCommands` no `settings.json`). Com
   `cd`, `;`, `&&`, `|` ou `>` na mesma linha, o comando inteiro fica no sandbox e toma 401. Filtre
   com `--jq` no `gh`; no `glab`, que não tem `--jq`, estreite pela própria API (`per_page`,
   `state`, `updated_after`).

## Arquivos

Todos locais, na raiz do repo do projeto:

| Arquivo | Para quem | O que tem |
|---|---|---|
| `CLAUDE.local.md` | Claude | Import da fonte quando preciso (Passo 0), o bloco do projeto e o bloco do processo pessoal. Até 200 linhas |
| `.claude/onboarding/guia.md` | Responsável | Mapa, fluxos, glossário, convenções, armadilhas, cada item como hipótese com prova |
| `.claude/onboarding/perguntas-para-o-time.md` | Responsável e time | O que a investigação não respondeu, com campo de resposta |
| `.claude/onboarding/<fonte>.patch` | Time | Diff proposto para a fonte (`AGENTS.md.patch`, `CLAUDE.md.patch`) ou, sem fonte, o `AGENTS.md` novo proposto |
| `.claude/onboarding/estado.json` | Skill | Rodada, SHA e data da última leitura, fontes lidas e as que falharam |
| `.claude/time-de-agentes.json` | Hook | Área sensível (`opusCodaDireto`), criado só na consolidação. Se já for versionado, vira `.claude/onboarding/time-de-agentes.json.patch` |
| `.claude/specs/` | Responsável | Specs locais até o time decidir se sobe spec |

Arquivo que passar de ~25 KB é quebrado em partes (`guia-1-mapa.md`, `guia-2-fluxos.md`...).

## Qual modo rodar

Leia `.claude/onboarding/estado.json`:

- **Não existe:** Rodada 1 (investigar e escrever o rascunho).
- **`"fase": "rascunho"`:** Consolidação. Se o guia ainda não tem nenhuma marca, diga ao
  responsável que falta marcar e pare.
- **`"fase": "consolidado"`:** Atualização pelo delta.

---

## Rodada 1: investigar e escrever o rascunho

### Passo 0: preparo

1. `git rev-parse --show-toplevel` e trabalhe a partir da raiz. `git fetch --all --prune`.
2. `git remote get-url origin`: `github.com` usa `gh`, outro host usa `glab` (skill `forja`).
   Rode `gh auth status` ou `glab auth status` sozinho (regra 8). Se falhar, a frente 3 vira
   lacuna com o erro e a rodada segue.
3. Descubra a branch de integração (a que recebe os MRs: `develop`, `staging`, `main`) pelo
   destino dos últimos MRs mergeados. Ela é a base de toda leitura de histórico.
4. **Fonte de instrução.** `git ls-files AGENTS.md CLAUDE.md` e `grep` dos dois no
   `.git/info/exclude`:
   - Só o `AGENTS.md` versionado: fonte = `AGENTS.md`; o `CLAUDE.local.md` começa com `@AGENTS.md`.
   - `CLAUDE.md` versionado (com ou sem `AGENTS.md`): fonte = `CLAUDE.md`. O Claude já o carrega,
     então o `CLAUDE.local.md` não importa nada. Se o `CLAUDE.md` não importa um `AGENTS.md`
     também versionado, o `CLAUDE.local.md` começa com `@AGENTS.md`.
   - Nenhum dos dois versionado: sem fonte. O `CLAUDE.local.md` fica sozinho e o patch propõe um
     `AGENTS.md` novo.
   - Arquivo de instrução que existe só local (no exclude ou não rastreado) é cópia pessoal, não
     do time: compare com a fonte e registre a diferença como conflito no guia.
5. **Projeto da empresa?** Jira e Confluence só entram em projeto da empresa. Sinais: forja num
   host corporativo (GitLab próprio, org da empresa no GitHub) e chave de ticket nos commits ou
   branches. Repo na conta pessoal do responsável é pessoal: pule a frente 4. Na dúvida, pergunte
   por modal. Se for da empresa, rode `getAccessibleAtlassianResources` e pergunte por modal o
   projeto Jira e o espaço Confluence, com a opção "não usa" e a sua recomendação (a chave que
   aparece nos commits, se houver). Sem acesso ou "não usa", a frente 4 não roda.
6. Acrescente ao `.git/info/exclude`, se ainda não estiverem e se o git não os rastrear:
   `CLAUDE.local.md`, `.claude/onboarding/`, `.claude/specs/`, `.claude/time-de-agentes.json`,
   `graphify-out/`. Anote no `estado.json` as linhas que você acrescentou.
7. `git ls-files | wc -l`. Acima de ~1.500 arquivos, ofereça o graphify por modal (com a
   recomendação primeiro). Se aceito, rode a skill `graphify` com saída em `graphify-out/`
   local e passe o caminho ao explorer de código.

### Passo 1: explorers em paralelo

Uma mensagem com uma chamada `Agent` (`subagent_type: explorer`) por frente: três, ou quatro em
projeto da empresa com Jira. Cada brief leva o **contrato de rigor** abaixo, o bloco da frente,
o caminho do repo, a branch de integração e, para a frente 4, o cloudId, o projeto Jira e o
espaço Confluence escolhidos no Passo 0. Teto de ~50 chamadas de ferramenta por explorer.

**Contrato de rigor (cole igual em todos os briefs):**

```
You are mapping a codebase the user has never seen. Strict evidence rules apply:
1. Every claim carries evidence: path:line, commit SHA, MR/pipeline/issue URL, or page URL.
   A claim without evidence is dropped or moved to GAPS as "not verified".
2. Tag each claim FACT (you saw it) or INFERENCE (you deduced it). For INFERENCE add one
   line of reasoning.
3. Call something a convention only if it appears in 3+ places, and give the count
   ("14 of 16 services use X"). List the exceptions with paths.
4. Report GAPS: what you looked for and did not find ("no integration tests under
   src/payments"), and what you could not read (permission denied, tool unavailable,
   rate limit), with the exact error.
5. Never copy secret values. For env vars and credentials, give the name and where it is read.
6. Read-only. Do not comment, label, push, or write anywhere.
Output format, one claim per line, grouped under the headings asked below:
  - [FACT|INFERENCE] <claim> | evidence: <...> | count: <n/m, if a pattern>
End with GAPS and with OPEN QUESTIONS (things only the team can answer).
```

**Frente 1: código e configuração**

```
Map the code and its configuration.
- STACK: language and framework versions, package manager, runtime (from manifests and lockfiles).
- COMMANDS: how to install, run, test (unit/integration/e2e), lint, typecheck, build, migrate.
  Quote the exact script. Mark which ones you actually saw wired in CI (cross-check .gitlab-ci.yml
  or .github/workflows).
- STRUCTURE: top-level folders and what lives in each; layers and the direction of dependencies.
- DOMAIN: main entities, states and transitions, money/date/permission logic; where each lives.
- PATTERNS: error handling, validation, data access, DI, logging, i18n, feature flags, UI
  component library and design tokens (if any). Counts required.
- TESTS: framework, where tests live, fixtures/factories, coverage of the domain folders.
- SENSITIVE CANDIDATES: auth, sessions, permissions, secrets, DB schema/migrations, payments,
  external integrations, CI/deploy files. Paths as globs.
- FRAGILITY SIGNALS: TODO/FIXME/HACK/XXX counts per folder, disabled or skipped tests,
  very large files, code marked deprecated or legacy.
- AGENT FILES: every AGENTS.md (including nested ones), .codex/, codex.md, .agents/,
  .cursorrules, CONTRIBUTING.md, linter and formatter configs. Summarize what each one requires.
- EXECUTION LIMITS: every rule in those files that restricts what an agent may run or touch
  without asking: full test suite or aggregate check, e2e, mobile tests, browser or emulator,
  dev servers, protected files (README, lockfile, generated code), push, merge, deploy,
  destructive infra commands (volumes, data reset). Quote each one with path:line.
```

**Frente 2: histórico git (~6 meses, na branch de integração)**

```
Mine git history on origin/<integration-branch> for the last 6 months.
- HOTSPOTS: files and folders changed most often
  (git log --since="6 months ago" --name-only --format= | sort | uniq -c | sort -rn).
- BREAKAGE: reverts, hotfixes, "fix" commits that touch the same files repeatedly; which areas
  they cluster in.
- COMMIT STYLE: message format (Conventional Commits? ticket key prefix like ABC-123? language),
  with counts.
- BRANCH STYLE: naming of remote branches (git branch -r --sort=-committerdate), integration
  vs release vs hotfix flow, tags and release cadence.
- OWNERSHIP: who changes which areas (git shortlog -sn per top folder). Names only, no emails.
- CHURN vs TESTS: hotspot files that have no test touching them in the same period.
```

**Frente 3: forja (GitLab com `glab`, GitHub com `gh`)**

```
Extract everything useful from the forge (host: <host>; use glab for GitLab, gh for GitHub).
Read-only. Run every gh/glab call as a single bare command: no cd, no ;, &&, | or > on the same
line. Only a bare call runs outside the sandbox with the keyring credential; anything chained
runs sandboxed and fails with 401. With gh, filter with --jq; with glab (no --jq), narrow the
request itself with per_page, state, updated_after. If a call still fails with 401, report the
exact error in GAPS; do not fall back to unauthenticated REST.
- MERGED MRs: last ~30 merged into <integration-branch>: size, time to merge, number of
  approvals, labels, MR template sections actually filled.
- REVIEW CULTURE: read the discussions of those MRs
  (glab api "projects/:fullpath/merge_requests/<iid>/discussions"). Group recurring reviewer
  demands into rules ("reviewers ask for a test on every bug fix": 9 of 30 MRs), with links.
- CI: pipeline stages and which jobs are blocking; failure rate of the last ~50 pipelines on
  the integration branch; flaky jobs (same job failing then passing on retry).
- PROTECTION: protected branches, required approvals, CODEOWNERS (root, docs/ or .gitlab/),
  MR templates (.gitlab/merge_request_templates/ or .github/).
- ISSUES and WIKI: open issues labeled bug/incident, recurring themes; wiki pages about
  architecture, setup, deploy, runbooks.
- ENVIRONMENTS: environments and deploy targets visible in CI or the forge.
```

**Frente 4: Jira e Confluence (só projeto da empresa, com o projeto escolhido no Passo 0)**

```
Use the Atlassian MCP tools (read-only) on cloudId <cloudId>. Scope: Jira project <KEY> and
Confluence space <SPACE> (either may be "none"; skip what is "none"). Do not search other
projects or spaces.
- ACTIVE WORK: epics and issues updated in the last 90 days, their states and workflow.
- BUSINESS RULES: rules, calculations and edge cases written in issues or pages, each with a link.
- GLOSSARY: domain terms as the business uses them, and the name the code uses if different.
- ARCHITECTURE and RUNBOOKS: pages on architecture, integrations, deploy, incidents, ADRs.
- INCIDENTS: postmortems or bug clusters, and the area of the code they point to.
```

### Passo 2: cruzar

A sessão principal junta os relatórios:

- **Conflito entre fontes vira item próprio.** Exemplo: o `AGENTS.md` manda rodar `make test`,
  mas o CI roda `pnpm test:ci`; a página do Confluence descreve um fluxo que o código não tem
  mais. Os dois lados entram, com prova, e o conflito vai para as perguntas ao time.
- **Hotspot sem teste, cluster de hotfix e reclamação recorrente de revisor** são as armadilhas
  candidatas. Cruze as três frentes antes de escrever.
- **Área sensível** = a lista fixa da `time-de-agentes` (auth, sessão e permissões, segredos,
  schema e migration, dependências, CI/deploy) mais o que o projeto mostrou (pagamento,
  integração externa, cálculo citado no Jira, dono em CODEOWNERS com aprovação obrigatória).
- Item que só um explorer viu e que é INFERÊNCIA fica como hipótese de confiança baixa.

### Passo 3: escrever

**`guia.md`.** Seções, nesta ordem: Como rodar; Mapa do código; Domínio e glossário; Fluxos
principais; Convenções do time; Como o time revisa; CI e deploy; Área sensível; Armadilhas;
Conflitos entre fontes; Lacunas. Cada item tem um ID e uma caixa:

```
- [ ] H014 (FATO) Os services usam Result<T, E> em vez de exceção (14 de 16).
      Prova: src/orders/service.ts:22, src/billing/service.ts:40. Exceções: src/legacy/*.
- [ ] H027 (INFERÊNCIA, confiança baixa) Mudança em src/pricing pede revisão do Fulano.
      Raciocínio: 7 de 8 MRs nessa pasta tiveram aprovação dele. Prova: !412, !430.
```

No topo do guia, a legenda de marcação:

```
Marque cada item:
  [x] confirmado
  [-] errado: escreva a correção na linha de baixo, começando com "Correção:"
  [?] não sei: o item vai para as perguntas ao time
  [ ] não lido
Anotação livre: linha começando com "Nota:" embaixo do item.
Depois rode /project-onboarding de novo para consolidar.
```

**`perguntas-para-o-time.md`.** Uma pergunta por item, agrupadas por tema. Cada uma diz por
que importa (o que muda no trabalho do Claude ou do responsável) e traz a hipótese atual, para
o time só confirmar ou corrigir. Sempre inclui: "O time versiona spec no repo? Onde?" e
"Posso propor um CLAUDE.md ao lado do AGENTS.md?". Campo `Resposta:` vazio embaixo de cada uma.

**`<fonte>.patch`.** Diff unificado contra a fonte atual, só com FATO de contagem alta ou
conflito resolvido a favor do código. Fato só do Claude não entra. Confira com
`git apply --check`. Sem fonte, o arquivo traz o `AGENTS.md` proposto inteiro.

**`CLAUDE.local.md`** (rascunho; os blocos ficam marcados como não validados até a consolidação).
A primeira linha segue o Passo 0, item 4: `@AGENTS.md` ou nada.

```
@AGENTS.md   (só quando o Passo 0 mandar)

<!-- project-onboarding: rodada 1, <data>, <SHA>. Não validado. -->

## Projeto (candidato a subir para o time)
- Comandos que o CI confirma: ...
- Branch de integração: ...; padrão de branch e de commit: ...
- O que os revisores cobram: ...
- Armadilhas: ...

## Meu processo (fica local)
- Restrições de execução (da fonte, com arquivo:linha): o que só roda ou só se toca com o ok do
  responsável. Vão copiadas no brief de todo `worker` e `code-reviewer`.
- Área sensível deste projeto: ... (o worker para e devolve se tocar)
- Portões antes do MR: ...
- Specs em .claude/specs/ (local).
- Sessões: back = ..., UI = ...; arquivo de estado: .claude/onboarding/estado-trabalho.md
```

**`estado.json`:**

```json
{"fase": "rascunho", "rodada": 1, "data": "<ISO>", "sha": "<origin/integração>",
 "branchIntegracao": "...", "forja": "gitlab|github", "host": "...",
 "fonte": "AGENTS.md|CLAUDE.md|null", "empresa": true,
 "jira": "<chave ou null>", "confluence": "<espaço ou null>",
 "excludeAcrescentado": ["CLAUDE.local.md", ".claude/onboarding/"],
 "fontesFalharam": [{"fonte": "...", "erro": "..."}], "graphify": false}
```

### Passo 4: entregar

Resposta curta ao responsável: quantas hipóteses por seção, quantas FATO e quantas INFERÊNCIA,
quantas perguntas ao time, as fontes que falharam (com o erro), e o caminho dos arquivos. Diga
o próximo passo: marcar o guia, levar as perguntas ao time e rodar a skill de novo.

---

## Consolidação

1. Leia o guia e as perguntas. Para cada item:
   - `[x]`: vira fato. Se é regra de trabalho (comando, convenção, proibição, área sensível),
     entra no `CLAUDE.local.md`.
   - `[-]` com `Correção:`: aplique a correção. Se a correção contradiz a prova, mantenha os dois
     e pergunte por modal qual vale.
   - `[?]`: fica no guia como hipótese e garante uma pergunta ao time.
   - `[ ]`: fica como está.
   - `Resposta:` preenchida nas perguntas: aplique ao item ligado e marque a pergunta como
     respondida, com a data.
2. Reescreva o `CLAUDE.local.md` só com itens confirmados e tire o aviso de não validado.
   Mantenha os dois blocos. Teto de 200 linhas: o detalhe fica no guia e o arquivo aponta.
3. Área sensível confirmada: mostre a lista ao responsável antes de gravar (é a trava do hook
   de edição). Se o `.claude/time-de-agentes.json` não existe, crie. Se existe e o git o rastreia,
   não toque nele: grave a proposta em `.claude/onboarding/time-de-agentes.json.patch`.
4. Atualize o `<fonte>.patch` com o que foi confirmado.
5. `estado.json`: `"fase": "consolidado"`, nova data e SHA.
6. Entregue: o que entrou como regra, o que segue aberto e o diff do `CLAUDE.local.md`.

## Atualização pelo delta

Quando o projeto já foi consolidado:

1. `git fetch`. Leia só o que mudou desde `estado.sha` e `estado.data`: commits na branch de
   integração, MRs mergeados e suas discussões, diff da fonte (e dos arquivos de instrução
   aninhados), pipelines e, se `estado.empresa`, issues e páginas do Jira/Confluence atualizadas
   no período. Refaça o item 4 do Passo 0: se a fonte mudou de arquivo, avise antes de seguir.
2. Volume pequeno (até ~30 commits e ~10 MRs): um explorer só, com o contrato de rigor e o
   escopo do delta. Volume maior: as frentes que tiveram mudança, em paralelo.
3. Mudança na fonte que contradiz o `CLAUDE.local.md` tem prioridade: a fonte vence e o item
   local vira hipótese de novo.
4. Escreva as novidades no guia numa seção `## Rodada N (<data>)`, com IDs novos e caixas `[ ]`,
   e liste o que deixaria de valer no `CLAUDE.local.md`. Não grave regra nova sem a marca:
   `estado.json` volta para `"fase": "rascunho"` e a próxima chamada consolida.

## Quando o responsável quiser subir para o time

Só quando ele pedir. O `<fonte>.patch` é aplicado. Se a fonte é o `AGENTS.md` e o time aceita
um `CLAUDE.md`, o bloco "Projeto" do `CLAUDE.local.md` vira `CLAUDE.md`, que importa o
`AGENTS.md`. As linhas correspondentes saem do `.git/info/exclude` e o MR, só de doc, sai pela
skill `review-pr`. O bloco "Meu processo", o guia e as perguntas continuam locais.

## O que a skill não faz

- Não escreve código nem corrige o que achar de errado: vira item do guia.
- Não roda a suíte de testes nem sobe servidor. Comandos entram como vistos no CI, não como
  executados.
- Não decide regra de negócio: o que o código sugere e ninguém confirmou continua hipótese.
