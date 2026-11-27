---
name: git-workflow
description: Branching, commits, worktrees e recuperação de erro de branch neste projeto. Use ao começar feature, commitar, abrir PR, ou quando commitou na branch errada.
---

# git-workflow

## When to use

- Começando feature nova (qual base, qual nome, worktree ou não).
- Na hora de commitar (formato de mensagem, o que agrupar num commit).
- Antes de abrir PR (o que rodar local, quais reviewers a matriz pede).
- Commitou na branch errada e precisa desfazer sem perder trabalho.
- Não sabe se pode commitar direto onde está (resposta: em `{{BASE_BRANCH}}` e `{{MAIN_BRANCH}}`, nunca).

## What it does

Aplica o fluxo de branch deste projeto, documentado em `docs/agents/git-workflow.md` — essa doc é a fonte de verdade; esta skill é o procedimento operacional. Divergência entre as duas: a doc ganha.

## Workflow

### Feature nova

Worktree dedicada é o **default** — isola a working tree quando há agentes/processos em paralelo e mantém a raiz limpa.

```bash
git worktree add .claude/worktrees/<nome> -b feature/<nome> {{BASE_BRANCH}}
cd .claude/worktrees/<nome>
pnpm install --frozen-lockfile
pnpm prisma generate
pnpm typecheck            # validar ANTES de começar a trabalhar
```

Base é sempre `{{BASE_BRANCH}}`, nunca `{{MAIN_BRANCH}}`. Prefixo da branch conforme a natureza: `feature/`, `fix/`, `refactor/`, `chore/`.

Não rodar Docker dentro da worktree — banco e serviços ficam compartilhados via raiz. Workers rodam na raiz, não duplicar processo.

### Commits

Conventional Commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`. Escopo opcional entre parênteses (`feat(auth):`).

- **Atômicos** — um commit, uma mudança coerente. Refactor não-relacionado vai em commit próprio.
- A mensagem diz **por quê**, não o quê — o diff já mostra o quê.
- **Atribuição só pelo trailer padrão no fim do commit**: `Co-Authored-By: Claude <noreply@anthropic.com>`. Nunca `Claude-Session:`, link de sessão nem "🤖 Generated with Claude Code" (em commit, corpo de PR ou comentário).
- Nunca commitar direto em `{{BASE_BRANCH}}` ou `{{MAIN_BRANCH}}`.

### Antes do PR

```bash
pnpm check && pnpm typecheck && pnpm test
git diff --name-only {{BASE_BRANCH}}..HEAD
```

A fatia passa no caminho pelo revisor do risco (`reviewer-opus` em área sensível, regra de negócio ou cálculo; `reviewer-sonnet` no resto); antes de abrir, a revisão final do diff consolidado é feita **uma vez**: `pr-reviewer` global (Fable) só em alto risco, `reviewer-opus` no resto. Cruze os paths tocados com a matriz em `docs/agents/agent-workflow.md` § Pre-PR review matrix e rode `/review-pr`, que despacha a revisão final e as lentes que a matriz pedir. Achado **crítico, alto ou médio** entra no loop de correção do `/review-pr` (máximo 3 voltas) e fecha **antes** de abrir; baixo vira recomendação no corpo — onde há auto-merge, o merge sai assim que o CI fica verde e review posterior não bloqueia nada.

### PR

{{#github}}
```bash
git push -u origin feature/<nome>
gh pr create --base {{BASE_BRANCH}} --title "<tipo>: <resumo>" --body-file <arquivo-do-corpo>
```
{{/github}}
{{#gitlab}}
```bash
git push -u origin feature/<nome>
glab mr create --target-branch {{BASE_BRANCH}} --title "<tipo>: <resumo>" --description "$(cat <arquivo-do-corpo>)"
```
{{/gitlab}}

O corpo segue `.github/pull_request_template.md`, escrito para quem não acompanhou o trabalho (cada código citado com uma cláusula dizendo o que é), com as oito seções, nesta ordem: `## Contexto`, `## O que mudou`, `## Como testar`, `## Evidências` (o vermelho antes do verde de cada fatia), `## Riscos e rollback`, `## Fora do escopo`, `## Revisão` (`- PR reviewer (Fable): **<veredito>**`, ou `(Opus)` quando a revisão final foi do `reviewer-opus`, com UM valor em negrito: aprovado, aprovado com ajustes, bloqueado ou dispensado, mais o resumo, a tabela de achados por gravidade e a correção automática) e `## Checklist`. O corpo **termina** com a linha "Desenvolvido com apoio do Claude Code." (sem emoji, sem link). Sem as seções e o veredito, o hook global `pr-revisao.sh` nega a abertura. Depois de abrir, a sessão principal põe os selos de quem revisou (`revisado-por-fable`, `revisado-por-opus`, `revisado-por-sonnet`, `revisado-por-codex` só com o revisor adversário ligado); Depois de abrir e pôr os selos, a sessão principal **comenta no PR** a lista de mudanças na forja (branch, PR aberto, fechado ou com a base trocada, rótulo criado ou posto, proteção, variável; uma linha cada, com o link) com {{#github}}`gh pr comment N --body-file F`{{/github}}{{#gitlab}}`glab mr note N -m "$(cat F)"`{{/gitlab}}, e repete a lista no relatório ao responsável. Não vai no corpo, porque os selos entram depois dele. Selo informa, não libera merge.

**Nunca push direto em `{{BASE_BRANCH}}` nem em `{{MAIN_BRANCH}}`**: todo trabalho vai em branch própria e entra por PR. PR importante só faz merge com o rótulo `revisado-por-humano`, posto pelo responsável depois do último commit — nenhum agente põe esse rótulo{{#gitlab}}, nem aprova o MR (`glab mr approve` é dele){{/gitlab}}.

`feature → {{BASE_BRANCH}}` pra validar no ambiente real. O PR `{{BASE_BRANCH}} → {{MAIN_BRANCH}}` fica **draft** acumulando o que já foi validado; vira ready quando o lote está pronto pra produção.

### Recuperação — commitei na branch errada

Antes de push, é barato:

```bash
git log --oneline -3                      # confirmar o que veio junto
git branch feature/<nome>                 # salvar o trabalho numa branch nova
git reset --hard origin/{{BASE_BRANCH}}    # devolver a branch errada ao remoto
git checkout feature/<nome>
```

Depois de push em branch protegida: **não force-push**. Abra PR de revert e avise, `reset` em branch compartilhada quebra o histórico de quem já puxou.

## Anti-patterns

- **`git push --force` em branch compartilhada.** Se precisou, algo antes deu errado — pare e pense.
- **Commit gigante "wip"** no fim do dia. Commit é unidade de revisão, não de backup.
- **Misturar refactor com feature** no mesmo commit — o reviewer não consegue separar o risco.
- **Abrir PR sem rodar `pnpm check && pnpm typecheck && pnpm test` local** — queimar CI é lento e ruidoso.
- **Worktree pra fix de uma linha** — o default é worktree, mas não é dogma; hotfix trivial na raiz é aceitável.

## When stuck

- `pnpm install` na worktree muito lento → conferir `enableGlobalVirtualStore` no `pnpm-workspace.yaml` (symlink pro store global). Flag é experimental: se quebrar build, remover e reinstalar.
- `git worktree add` reclama que a branch existe → ou reusar (`git worktree add <path> <branch>` sem `-b`), ou escolher outro nome.
- CI vermelho e não reproduz local → conferir se rodou `pnpm prisma generate` na worktree; client desatualizado é a causa mais comum.
{{#github}}
- Não sabe se a branch já mergeou → `gh pr view <branch> --json state,mergedAt`. O git local mente sobre squash merge; o `gh` não.
{{/github}}
{{#gitlab}}
- Não sabe se a branch já mergeou → `glab mr list --source-branch <branch> --all -F json | jq '.[] | {iid, state, merged_at}'`. O git local mente sobre squash merge; o `glab` não.
{{/gitlab}}
