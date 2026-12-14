---
name: cleanup-merged-local
description: Remove worktrees e branches locais cujos PRs/MRs já foram mergeados (GitHub com gh ou GitLab com glab, conforme a origem do repo). Use após confirmar merge, em "limpa branches e worktrees mergeadas", ou quando a lista de worktrees e branches acumulou trabalho antigo.
---

# cleanup-merged-local

Copiada de `lms-centraleng-v2/.claude/skills/cleanup-merged-local` (16/10) e adaptada para os dois tipos de forja: a forja segue a origem do repo (`git remote get-url origin`: github.com → `gh`; GitLab → `glab`, e PR vira MR).

## When to use

- Depois de confirmar que um PR/MR mergeou.
- Quando `git worktree list` ou `git branch` acumulou trabalho já entregue.
- Antes de começar feature nova, pra não herdar worktree velha com dependências stale.

## What it does

Lista worktrees e branches locais, verifica na forja quais têm PR/MR já mergeado, e remove **só esses** — worktree e branch local. Nunca toca em branch com PR/MR aberto, sem PR/MR, ou com mudança não commitada. Tudo o que não pode ser removido vira relatório para o humano decidir.

## Workflow

1. Levantar o estado:

   ```bash
   git remote get-url origin
   git fetch -q origin --prune
   git worktree list --porcelain
   git branch --format='%(refname:short)'
   ```

2. Para cada branch local que não seja a branch de integração do projeto (o `CLAUDE.md` do projeto diz qual; na falta, `staging`), `main` ou `master`, checar o PR/MR. Cada comando roda sozinho na linha, sem pipe, `||` nem redirecionamento (sandbox da skill `forja`):

   ```bash
   # GitHub (sem PR: o gh sai com erro, e isso conta como "sem PR")
   gh pr view <branch> --json number,state,mergedAt --jq '{number,state,mergedAt}'
   # GitLab (a resposta vem em JSON, com iid, state e merged_at; leia os campos direto)
   glab mr list --source-branch <branch> --all -F json
   ```

3. Classificar:
   - `MERGED` / `merged` → candidata a remoção.
   - aberto → deixar, o trabalho está vivo.
   - fechado sem merge → deixar e reportar (pode ter sido reaberto em outro lugar, ex.: migração de forja).
   - sem PR/MR → deixar e **reportar**: pode ser trabalho local não publicado. Nunca deletar por conta própria.
   - worktree destacada (sem branch) → reportar.

4. Antes de remover, verificar que não há trabalho perdido:

   ```bash
   git -C <path-da-worktree> status --porcelain
   git log <branch> --not origin/<branch-de-integração> --oneline
   git log <branch> --not --remotes --oneline   # commits que só existem nesta máquina
   ```

   Qualquer arquivo modificado (fora de links ignorados como `node_modules`), ou commit que só existe aqui, **aborta a remoção daquela branch** e vira aviso no relatório.

5. Remover as aprovadas:

   ```bash
   git worktree remove <path>
   git branch -d <branch>
   ```

   `-d` (não `-D`) de propósito: se o git recusar, há commit não mergeado e a checagem anterior falhou — investigue em vez de forçar.

6. Reportar: removidas, mantidas (e por quê), abortadas (e o que salvou), e o comando exato que o humano pode rodar para cada item que ele decidir remover.

## Anti-patterns

- **Nunca `git branch -D`** nem `git worktree remove --force` em limpeza automática. Force existe pra quando o humano decidiu, não pra rotina.
- **Nunca deletar branch sem PR/MR** — ausência de PR não é ausência de valor.
- **Nunca remover a worktree em que a sessão (ou outra sessão ativa) está rodando** — checar o cwd e as worktrees em uso por outros agentes antes.
- Não confiar em `git branch --merged`: ele diz "merged na ref local", que pode estar desatualizada. A verdade está no PR/MR.

## When stuck

- Várias PRs/MRs para a mesma branch → listar e pedir pro humano escolher.
- `git worktree remove` reclama de lock → `git worktree prune` primeiro, depois tentar de novo.
- Branch mergeada por squash aparece como não mergeada pro git → o estado merged da forja é a fonte correta; siga ele, não o git.
