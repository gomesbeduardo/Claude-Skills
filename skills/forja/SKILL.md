---
name: forja
description: Referência de tradução entre gh (GitHub) e glab (GitLab) para escolher a CLI pela origem do repo. A sessão principal não roda comando de forja: delega ao agente `forja`. Vale por cima de skill de terceiros que mande usar gh.
---

# Forja: GitHub (`gh`) ou GitLab (`glab`)

Veja a origem: `git remote get-url origin`. Contém `github.com` → `gh`. Qualquer outro host
(o GitLab corporativo, `gitlab.*`, `git.avmb.com.br`) → `glab`, e o PR se chama MR.

| GitHub | GitLab |
|---|---|
| `gh pr create --base B --body-file F` | `glab mr create --target-branch B --description-file F` |
| `gh pr view N --json …` | `glab mr view N -F json` (campos `target_branch`, `labels`, `sha`, `web_url`) |
| `gh pr diff N` | `glab mr diff N` |
| `gh pr comment N --body-file F` | `glab api --method POST projects/:fullpath/merge_requests/N/notes -F body=@F` (comentário a partir de arquivo) |
| `gh pr merge` | `glab mr merge` |
| `gh pr edit N --add-label X` | `glab mr update N --label X` |
| `gh issue create/list/view/comment/close` | `glab issue create/list/view/note/close` |
| `gh issue edit --add-label` | `glab issue update --label` |
| `gh run list/view` | `glab ci list/view`; log de job: `glab ci trace` |
| `gh api` | `glab api` (REST do GitLab, `projects/:id/...`) |
| `gh secret set` | `glab variable set --masked` |
| `--jq` | sem pipe: `-F json` (ou `--output json`) e estreite pelos parâmetros da API (`per_page`, `state`) |

O `glab` lê o corpo do MR com `--description-file F`, como o `gh` lê com `--body-file F`. O hook `pr-revisao` nega stdin (`-`) e o hook `forja-sozinha` nega substituição de comando.

## Sandbox

`gh`, `glab`, `git fetch/pull/push/clone/ls-remote` e `docker` estão em `sandbox.excludedCommands`:
rodam fora do sandbox, sem `dangerouslyDisableSandbox`, desde que sozinhos na linha e a partir da
pasta do repo. Nada de `git -C`, `cd ... &&`, `|`, `;`, `$(...)` nem `>` no mesmo comando: encadeado,
o comando inteiro fica no sandbox e falha (401, "could not read Username"). No `gh`, filtre com
`--jq`, nunca com `| jq`.

- Template de PR: `.github/pull_request_template.md`; de MR: `.gitlab/merge_request_templates/Default.md`.
- CI: GitHub Actions em `.github/workflows/`; GitLab CI em `.gitlab-ci.yml`.
- Num repo GitLab, `glab mr approve` é do responsável, nunca do Claude (o GitLab deixa aprovar o
  próprio MR).
- Projeto com dois remotos: o `CLAUDE.md` do projeto diz qual é o principal; a cópia secundária
  só recebe push quando o responsável pede.
