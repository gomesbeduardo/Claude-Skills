---
id: cleanup-branch
title: "Cleanup pós-merge (cleanup-branch.yml)"
group: ci
doc: ops
toggle: ci-cd
order: 65
placeholders: []
---

## `cleanup-branch.yml` — auto-delete remote branches após merge

```yaml
name: Cleanup merged branches

on:
  pull_request:
    types: [closed]
    branches: [staging, main]

jobs:
  cleanup:
    if: github.event.pull_request.merged == true
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - name: Delete merged feature branch
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          BRANCH: ${{ github.event.pull_request.head.ref }}
          REPO: ${{ github.repository }}
        run: |
          # Lista de PROTEGIDAS, não de prefixos permitidos: o workflow só dispara
          # em PR merged pra tronco, então qualquer head ref aqui é branch de
          # trabalho. Filtrar por prefixo (feature/*, fix/*…) quebra em silêncio
          # quando o gerenciador de worktrees gera nomes com outro padrão
          # (ex.: <git-username>/<tarefa>) — ver § Worktrees.
          case "$BRANCH" in
            main | master | staging | develop)
              echo "Skipped: $BRANCH (protected)"
              ;;
            *)
              gh api "repos/$REPO/git/refs/heads/$BRANCH" --method DELETE
              echo "Deleted: $BRANCH"
              ;;
          esac
```
