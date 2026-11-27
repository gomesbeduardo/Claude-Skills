---
name: cleanup-merged-local
description: Remove worktrees e branches locais cujos PRs já foram mergeados. Use após confirmar merge, ou quando o disco/lista de branches acumulou trabalho antigo.
---

# cleanup-merged-local

## When to use

- Depois de confirmar que um PR mergeou (manualmente ou pelo fim do babysit).
- Quando `git worktree list` ou `git branch` acumulou trabalho já entregue.
- Antes de começar feature nova, pra não herdar worktree velha com dependências stale.

## What it does

Lista worktrees e branches locais, verifica na forja ({{#github}}GitHub{{/github}}{{#gitlab}}GitLab{{/gitlab}}) quais têm PR já mergeado, e remove **só esses** — worktree e branch local. Complementa o auto-delete da branch **remota** feito pelo workflow de cleanup no CI: aquele limpa o remoto, este limpa o seu disco. Nunca toca em branch com PR aberto, sem PR, ou com mudança não-commitada.

## Workflow

1. Levantar o estado:

   ```bash
   git worktree list --porcelain
   git branch --format='%(refname:short)'
   ```

2. Para cada branch local que não seja `{{BASE_BRANCH}}` nem `{{MAIN_BRANCH}}`, checar o PR:

{{#github}}
   ```bash
   gh pr view <branch> --json number,state,mergedAt --jq '{number,state,mergedAt}' 2>/dev/null || echo "sem PR"
   ```
{{/github}}
{{#gitlab}}
   ```bash
   glab mr list --source-branch <branch> --all -F json | jq '.[] | {iid, state, merged_at}'   # lista vazia = sem MR
   ```
{{/gitlab}}

3. Classificar:
{{#github}}
   - `state=MERGED` → candidata a remoção.
   - `state=OPEN` → deixar, o trabalho está vivo.
{{/github}}
{{#gitlab}}
   - `state=="merged"` → candidata a remoção.
   - `state=="opened"` → deixar, o trabalho está vivo.
{{/gitlab}}
   - sem PR → deixar e **reportar**: pode ser trabalho local não publicado. Nunca deletar por conta própria.

4. Antes de remover, verificar que não há trabalho perdido:

   ```bash
   git -C <path-da-worktree> status --porcelain
   git log <branch> --not {{BASE_BRANCH}} --oneline
   ```

   Qualquer arquivo modificado, ou commit que não está na base, **aborta a remoção daquela branch** e vira aviso no relatório.

5. Remover as aprovadas:

   ```bash
   git worktree remove <path>
   git branch -d <branch>
   ```

   `-d` (não `-D`) de propósito: se o git recusar, há commit não mergeado e a checagem anterior falhou — investigue em vez de forçar.

6. Reportar: removidas, mantidas (e por quê), abortadas (e o que salvou).

## Anti-patterns

- **Nunca `git branch -D`** nem `git worktree remove --force` em limpeza automática. Force existe pra quando o humano decidiu, não pra rotina.
- **Nunca deletar branch sem PR** — ausência de PR não é ausência de valor.
- **Nunca remover a worktree em que a sessão está rodando** — checar o cwd antes.
- Não confiar em `git branch --merged`: ele diz "merged na ref local", que pode estar desatualizada. A verdade está no PR.

## When stuck

{{#github}}
- `gh pr view <branch>` ambíguo (várias PRs pra mesma branch) → listar e pedir pro humano escolher.
{{/github}}
{{#gitlab}}
- `glab mr list --source-branch <branch>` devolve vários MRs pra mesma branch → listar e pedir pro humano escolher.
{{/gitlab}}
- `git worktree remove` reclama de lock → `git worktree prune` primeiro, depois tentar de novo.
- Branch mergeada por squash aparece como não-mergeada pro git → o estado de merged da forja ({{#github}}`state=MERGED` do `gh`{{/github}}{{#gitlab}}`state=="merged"` do `glab`{{/gitlab}}) é a fonte correta; siga ele, não o git.
