---
name: forja
description: Use antes de qualquer comando de GitHub ou GitLab (PR/MR, issue, rótulo, CI, API, variável) para escolher entre gh e glab e traduzir o comando. Vale por cima de skill de terceiros que mande usar gh.
---

# Forja: GitHub (`gh`) ou GitLab (`glab`)

Veja a origem: `git remote get-url origin`. Contém `github.com` → `gh`. Qualquer outro host
(o GitLab corporativo, `gitlab.*`, `git.avmb.com.br`) → `glab`, e o PR se chama MR.

| GitHub | GitLab |
|---|---|
| `gh pr create --base B --body-file F` | `glab mr create --target-branch B --description "$(cat F)"` |
| `gh pr view N --json …` | `glab mr view N -F json` (campos `target_branch`, `labels`, `sha`, `web_url`) |
| `gh pr diff N` | `glab mr diff N` |
| `gh pr comment` | `glab mr note` |
| `gh pr merge` | `glab mr merge` |
| `gh pr edit N --add-label X` | `glab mr update N --label X` |
| `gh issue create/list/view/comment/close` | `glab issue create/list/view/note/close` |
| `gh issue edit --add-label` | `glab issue update --label` |
| `gh run list/view` | `glab ci list/view`; log de job: `glab ci trace` |
| `gh api` | `glab api` (REST do GitLab, `projects/:id/...`) |
| `gh secret set` | `glab variable set --masked` |
| `--jq` | `-F json \| jq` |

- Template de PR: `.github/pull_request_template.md`; de MR: `.gitlab/merge_request_templates/Default.md`.
- CI: GitHub Actions em `.github/workflows/`; GitLab CI em `.gitlab-ci.yml`.
- Num repo GitLab, `glab mr approve` é do responsável, nunca do Claude (o GitLab deixa aprovar o
  próprio MR).
- Projeto com dois remotos: o `CLAUDE.md` do projeto diz qual é o principal; a cópia secundária
  só recebe push quando o responsável pede.
