---
id: babysit-ratchet
title: "Babysit ratchet ciclo"
group: tooling
doc: agent-workflow
toggle: agent-tooling
order: 73
placeholders: []
---

## Babysit ratchet ciclo

Quality gate só desce (`break: 50`). Quando um PR melhora baseline (remove warning, reduz complexity), alguém precisa rodar `pnpm quality:baseline` pra absorver. Babysit-pr step 8 automatiza isso.

{{#github}}
### Trigger

Após merge de qualquer PR, query annotations do quality.yml workflow:

```bash
sha=$(gh pr view <n> --json mergeCommit --jq '.mergeCommit.oid')
run_id=$(gh run list --workflow quality.yml --commit "$sha" --json databaseId,conclusion --jq '[.[] | select(.conclusion=="success")][0].databaseId')
[ -z "$run_id" ] && exit 0  # nenhuma run sucesso pra esse SHA

job_id=$(gh run view "$run_id" --json jobs --jq '.jobs[0].databaseId')
improved=$(gh api "repos/{owner}/{repo}/check-runs/$job_id/annotations" --jq '.[] | select(.title=="QUALITY_IMPROVED")' | wc -l)
```

Se `improved > 0`: melhoria detectada.

{{/github}}
{{#gitlab}}
### Trigger

O sinal `QUALITY_IMPROVED` vem do job de qualidade do CI, e o CI gerado pelo init (docs/agents/ops.md) não é GitLab CI. Enquanto o pipeline não for portado para `.gitlab-ci.yml` com um job de qualidade que exponha esse sinal (artefato ou saída do job, lida com `glab ci trace <job-id>`), o gatilho é **manual**: depois do merge de um MR, rodar `pnpm quality:measure` e, se a baseline melhorou, seguir a automação abaixo.

{{/gitlab}}### Ratchet automation

1. Criar worktree de ratchet:

```bash
ts=$(date +%Y%m%d-%H%M%S)
git worktree add ".claude/worktrees/quality-ratchet-$ts" -b "chore/quality-ratchet-$ts" origin/staging
cd ".claude/worktrees/quality-ratchet-$ts"
pnpm install --frozen-lockfile
pnpm prisma generate
```

2. Medir + ratchet:

```bash
pnpm quality:measure
pnpm quality:baseline
```

3. Commit + push + PR:

{{#github}}
```bash
git add quality-baseline.json
git commit -m "chore(quality): ratchet baseline — improvement from PR #<n>"
git push -u origin "chore/quality-ratchet-$ts"
gh pr create --base staging --title "chore(quality): ratchet baseline (PR #<n>)" --body "Auto-ratchet detectado a partir do PR #<n>. Diff: só quality-baseline.json."
```
{{/github}}
{{#gitlab}}
```bash
git add quality-baseline.json
git commit -m "chore(quality): ratchet baseline — improvement from PR #<n>"
git push -u origin "chore/quality-ratchet-$ts"
glab mr create --target-branch staging --title "chore(quality): ratchet baseline (PR #<n>)" --description "Ratchet detectado a partir do PR #<n>. Diff: só quality-baseline.json."
```
{{/gitlab}}

4. **Não babysit recursivo** — PR ratchet usa auto-merge nativo (test verde + quality unchanged + não-draft).

### Skip quando

- Nenhum sinal `QUALITY_IMPROVED` na run mergeada
- PR mergeado já é um ratchet (`chore(quality): ratchet` no título) — evita loop infinito
