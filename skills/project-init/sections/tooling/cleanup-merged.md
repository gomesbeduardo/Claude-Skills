---
id: cleanup-merged
title: "Cleanup pós-merge"
group: tooling
doc: agent-workflow
toggle: agent-tooling
order: 74
placeholders: []
---

## Cleanup pós-merge

Dois mecanismos complementares:

{{#github}}
1. **Auto-delete remoto** — `.github/workflows/cleanup-branch.yml` (GitHub Actions). Dispara em `pull_request: closed` e deleta a branch remota quando o PR foi merged. Precisa `permissions: contents: write` no workflow. Filtra por **lista de branches protegidas**, não por prefixo permitido: prefixo quebra em silêncio quando o gerenciador de worktrees gera nomes com outro padrão.
{{/github}}
{{#gitlab}}
1. **Auto-delete remoto** — no GitLab, ligue a opção do projeto "Delete source branch" (por padrão em todo MR, ou marcada ao mergear): a branch remota some no merge, sem workflow. As branches protegidas ficam de fora por definição do próprio GitLab. (O workflow `cleanup-branch.yml` descrito no `ops.md` não é GitLab CI e não vale aqui.)
{{/gitlab}}

2. **Cleanup local** — skill `cleanup-merged-local`. Lista as worktrees pelo inventário do gerenciador (e `git worktree list` como conferência, que pega também as criadas no fallback manual), checa se a branch tem PR merged ({{#github}}`gh pr view`{{/github}}{{#gitlab}}`glab mr list --source-branch`{{/gitlab}}), e remove pelo gerenciador — que apaga pasta, branch e card num passo. Duas guardas: `git status --porcelain` vazio antes de forçar, e nunca rodar de dentro da worktree que vai ser removida. Roda manualmente ou integra com `babysit-pr` (executar após merge confirmado).

Resultado: nem branches remotas órfãs, nem worktrees acumulando em disco.
