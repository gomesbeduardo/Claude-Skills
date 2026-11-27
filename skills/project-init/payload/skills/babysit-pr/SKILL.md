---
name: babysit-pr
description: Monitora um PR até o merge — poll de CI, leitura e resolução de comentários de review, e detecção de melhoria de qualidade após o merge. Use depois de abrir PR, ou quando pedirem pra acompanhar até mergear.
---

# babysit-pr

## When to use

- Acabou de abrir PR e quer acompanhar até o merge sem ficar olhando manualmente.
- CI vermelho e precisa saber o que quebrou.
- Tem comentário de review pendente pra endereçar e resolver.
- Pediram pra "acompanhar o PR" / "avisar quando mergear".

## What it does

Faz poll do estado do PR, reporta e age: conserta o que o CI apontou, responde e resolve conversas de review, e depois do merge verifica se o PR melhorou a baseline de qualidade. Não mergeia por conta própria — merge é do auto-merge do CI ou do humano.

## Workflow

### 1. Estado inicial

{{#github}}
```bash
gh pr view <n> --json number,title,state,isDraft,mergeable,mergeStateStatus,reviewDecision
gh pr checks <n>
```
{{/github}}
{{#gitlab}}
```bash
glab mr view <n> -F json | jq '{iid, title, state, draft, has_conflicts, detailed_merge_status}'
glab ci status
```
{{/gitlab}}

Declare o estado antes de agir: draft ou ready, mergeable ou conflito, CI passando ou não, review pendente ou não.

### 2. Loop de poll

Intervalo de ~60s. A cada volta:

{{#github}}
```bash
gh pr checks <n> --json name,state,link
gh pr view <n> --json state,mergedAt,mergeStateStatus,reviewDecision
```

Parar o loop quando: `state=MERGED`, `state=CLOSED`, ou surgir algo que exija decisão humana (conflito, review pedindo mudança de escopo).
{{/github}}
{{#gitlab}}
```bash
glab ci status
glab mr view <n> -F json | jq '{state, merged_at, detailed_merge_status}'
```

Parar o loop quando: `state=="merged"`, `state=="closed"`, ou surgir algo que exija decisão humana (conflito, review pedindo mudança de escopo).
{{/gitlab}}

### 3. CI vermelho

{{#github}}
```bash
gh run view <run-id> --log-failed
```
{{/github}}
{{#gitlab}}
```bash
glab ci view            # acha o job que falhou
glab ci trace <job-id>  # log do job
```
{{/gitlab}}

Ler o log **antes** de mexer em código — chutar consome volta de CI. Ordem de suspeita, da mais comum pra menos:

1. Client do ORM não regenerado no ambiente de CI.
2. Teste que depende de ordem ou de tempo (flaky) — rodar de novo confirma.
3. Lockfile dessincronizado do `package.json`.
4. Typecheck quebrando em arquivo que o diff não tocou (mudança de tipo compartilhado).

Consertar, commitar com `fix:` referenciando o que quebrou, e voltar ao poll.

### 4. Comentários de review

{{#github}}
```bash
gh pr view <n> --comments
gh api repos/{owner}/{repo}/pulls/<n>/comments --jq '.[] | {id, path, line, body, in_reply_to_id}'
```

Para cada comentário: endereçar no código **ou** responder por que não vai mudar. Depois de endereçar e pushar, resolver a conversa:

```bash
gh api graphql -f query='mutation { resolveReviewThread(input: {threadId: "<thread-id>"}) { thread { isResolved } } }'
```
{{/github}}
{{#gitlab}}
```bash
glab mr view <n> --comments
glab api projects/:id/merge_requests/<n>/discussions | jq '.[] | {id, resolved: .notes[0].resolved, path: .notes[0].position.new_path, line: .notes[0].position.new_line, body: .notes[0].body}'
```

Para cada comentário: endereçar no código **ou** responder por que não vai mudar (`glab mr note <n> -m '<resposta>'`). Depois de endereçar e pushar, resolver a conversa:

```bash
glab api -X PUT "projects/:id/merge_requests/<n>/discussions/<discussion-id>?resolved=true"
```
{{/gitlab}}

Nunca resolver conversa sem endereçar ou responder — resolver calado é o jeito mais rápido de perder a confiança do reviewer.

### 5. Pós-merge

Confirmar e limpar:

{{#github}}
```bash
gh pr view <n> --json mergedAt,mergeCommit
```
{{/github}}
{{#gitlab}}
```bash
glab mr view <n> -F json | jq '{merged_at, merge_commit_sha}'
```
{{/gitlab}}

Depois do merge confirmado, rodar a skill `cleanup-merged-local` pra remover worktree e branch local.

{{#quality}}
### 6. Ratchet de qualidade

O quality gate só desce. Quando um PR melhora a baseline (remove warning, reduz duplicação), alguém precisa absorver — senão a folga fica no chão e a próxima regressão passa.

{{#github}}
```bash
sha=$(gh pr view <n> --json mergeCommit --jq '.mergeCommit.oid')
run_id=$(gh run list --workflow quality.yml --commit "$sha" --json databaseId,conclusion \
  --jq '[.[] | select(.conclusion=="success")][0].databaseId')
[ -z "$run_id" ] && exit 0

job_id=$(gh run view "$run_id" --json jobs --jq '.jobs[0].databaseId')
gh api "repos/{owner}/{repo}/check-runs/$job_id/annotations" --jq '.[] | select(.title=="QUALITY_IMPROVED")'
```

Havendo annotation `QUALITY_IMPROVED`, abrir o PR de ratchet:

```bash
ts=$(date +%Y%m%d-%H%M%S)
git worktree add ".claude/worktrees/quality-ratchet-$ts" -b "chore/quality-ratchet-$ts" origin/{{BASE_BRANCH}}
cd ".claude/worktrees/quality-ratchet-$ts"
pnpm install --frozen-lockfile && pnpm prisma generate
pnpm quality:measure && pnpm quality:baseline
git add quality-baseline.json
git commit -m "chore(quality): ratchet baseline — melhoria vinda do PR #<n>"
git push -u origin "chore/quality-ratchet-$ts"
gh pr create --base {{BASE_BRANCH}} --title "chore(quality): ratchet baseline (PR #<n>)" \
  --body "Ratchet automático detectado a partir do PR #<n>. Diff: só quality-baseline.json."
```

**Não fazer babysit do PR de ratchet** — ele usa auto-merge nativo. Babysit recursivo é loop infinito.

Pular o ratchet quando: não há annotation `QUALITY_IMPROVED`, ou o PR mergeado já era um ratchet (título contém `chore(quality): ratchet`).
{{/github}}
{{#gitlab}}
A detecção automática da melhoria (annotation `QUALITY_IMPROVED` do job de qualidade) depende do CI, e o CI gerado pelo init (`docs/agents/ops.md`) não é GitLab CI. Enquanto o pipeline não for portado para `.gitlab-ci.yml` com um job de qualidade que exponha esse sinal (artefato ou saída do job, lido com `glab ci trace`), o ratchet é **manual**: depois do merge, rode a medição e, se a baseline melhorou, abra o MR de ratchet.

```bash
ts=$(date +%Y%m%d-%H%M%S)
git worktree add ".claude/worktrees/quality-ratchet-$ts" -b "chore/quality-ratchet-$ts" origin/{{BASE_BRANCH}}
cd ".claude/worktrees/quality-ratchet-$ts"
pnpm install --frozen-lockfile && pnpm prisma generate
pnpm quality:measure && pnpm quality:baseline
git add quality-baseline.json
git commit -m "chore(quality): ratchet baseline — melhoria vinda do PR #<n>"
git push -u origin "chore/quality-ratchet-$ts"
glab mr create --target-branch {{BASE_BRANCH}} --title "chore(quality): ratchet baseline (PR #<n>)" \
  --description "Ratchet detectado a partir do PR #<n>. Diff: só quality-baseline.json."
```

**Não fazer babysit do MR de ratchet.** Babysit recursivo é loop infinito. Pular o ratchet quando o MR mergeado já era um ratchet (título contém `chore(quality): ratchet`).
{{/gitlab}}
{{/quality}}

## Anti-patterns

- **Mergear por conta própria.** Merge é do auto-merge ou do humano; babysit observa e conserta.
- **Push sem ler o log de CI** — chutar custa uma volta inteira de CI.
- **Resolver conversa de review sem endereçar nem responder.**
- **Poll agressivo** (a cada 5s) — queima rate limit da API por nada.
- **Consertar achado de review expandindo o escopo do PR.** Achado fora de escopo vira issue, não commit neste PR.
- **Babysit de PR draft** esperando merge — draft não mergeia. Avisar e parar.

## When stuck

{{#github}}
- `mergeStateStatus=BLOCKED` com CI verde → falta review obrigatório ou branch protection. Reportar ao humano; não dá pra resolver do lado de cá.
- `mergeable=CONFLICTING` → parar o loop e avisar. Resolver conflito é decisão, não automação.
- CI verde e o PR não mergeia sozinho → conferir se está draft, e se o auto-merge está habilitado (`gh pr view <n> --json autoMergeRequest`).
{{/github}}
{{#gitlab}}
- `detailed_merge_status` diferente de `mergeable` com CI verde (ex.: `not_approved`, `discussions_not_resolved`, `blocked_status`) → falta aprovação, conversa por resolver ou regra de proteção. Reportar ao humano; aprovar o MR (`glab mr approve`) é dele, nunca daqui.
- `has_conflicts=true` → parar o loop e avisar. Resolver conflito é decisão, não automação.
- CI verde e o PR não mergeia sozinho → conferir se está draft, e se o merge automático ao fim do pipeline está habilitado (`glab mr view <n> -F json | jq '.merge_when_pipeline_succeeds'`).
{{/gitlab}}
- Mesmo teste falhando de forma intermitente → é flaky, não é o seu diff. Reportar como achado separado em vez de tentar consertar no PR.
