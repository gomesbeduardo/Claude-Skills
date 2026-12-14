# Forjas — ler e publicar

O núcleo da revisão é o mesmo nas duas forjas; muda só como se lê e como se publica. Escolha a
forja pela skill `forja` (`git remote get-url origin`). Leitura com a autenticação que já existe
(`glab auth status`, `gh auth status`); nunca grave nem mostre token. Fora do sandbox, o `glab`
precisa do chaveiro do sistema: sem ele, a API falha e a revisão fica **parcial**.

Fontes (conferidas em 22/10/2026): GitLab [merge requests](https://docs.gitlab.com/api/merge_requests/),
[discussions](https://docs.gitlab.com/api/discussions/), [glab api](https://docs.gitlab.com/cli/api/);
GitHub [pulls](https://docs.github.com/en/rest/pulls/pulls),
[review comments](https://docs.github.com/en/rest/pulls/comments), [gh pr view](https://cli.github.com/manual/gh_pr_view).

## Local (branch sem PR/MR)

```sh
git fetch origin <base>
base=$(git merge-base origin/<base> <branch>); head=$(git rev-parse <branch>)
git diff --stat $base...$head; git diff $base...$head
```

## GitLab (`glab`, também em instância própria)

Cada comando roda sozinho na linha, sem `|`, `;`, `$(...)` nem `>`: encadeado, ele fica no sandbox e falha. O agente lê o JSON e escolhe os campos.

Leitura (`:id` é o projeto do remoto atual; testado em `git.avmb.com.br`):

```sh
glab mr view <iid> --output json   # leia state, draft, source_branch, target_branch, sha, diff_refs
glab api --paginate "projects/:id/merge_requests/<iid>/diffs?per_page=100"   # leia old_path, new_path, renamed_file, deleted_file, collapsed, too_large
glab api --paginate "projects/:id/merge_requests/<iid>/discussions?per_page=100"
glab api "projects/:id/merge_requests/<iid>/pipelines"
git fetch origin <source_branch>   # o diff local é git diff <base_sha>...<head_sha>
```

- `diff_refs` (`base_sha`, `start_sha`, `head_sha`) vem vazio logo depois de criar o MR; espere
  e leia de novo.
- `collapsed: true` dá para buscar à parte; `too_large: true` não vem pela API: leia pelo git
  local e diga no relatório. O endpoint `/changes` está obsoleto desde a 15.7: não use.

Publicar (só no modo publicar). Comentário ancorado é uma **discussion** com `position`; nota
simples (`…/notes`) não tem âncora e serve para o resumo.

```sh
glab api --method POST projects/:fullpath/merge_requests/<iid>/notes -F body=@resumo.md
glab api projects/:id/merge_requests/<iid>/discussions --input achado-1.json
```

```json
{"body": "…",
 "position": {"position_type": "text", "base_sha": "…", "start_sha": "…", "head_sha": "…",
              "old_path": "src/a.ts", "new_path": "src/a.ts", "new_line": 42}}
```

- Linha adicionada: só `new_line`. Linha removida: só `old_line`. Linha de contexto sem mudança:
  as duas (podem diferir). Arquivo renomeado: `old_path` e `new_path` diferentes.
- Os três SHAs vêm do `diff_refs` do head revisado. Caminho com campo aninhado vai por
  `--input` (JSON), não por `-F 'position[…]'`.
- Não resolva nem apague discussion de ninguém.

## GitHub (`gh`)

Leitura:

```sh
gh pr view <n> --json state,isDraft,baseRefName,headRefName,baseRefOid,headRefOid,files,title,body
gh api --paginate "repos/{owner}/{repo}/pulls/<n>/files?per_page=100"      # até 3000 arquivos
gh api --paginate "repos/{owner}/{repo}/pulls/<n>/comments?per_page=100"
gh pr checks <n>
```

Publicar: um comentário por achado e o resumo como comentário do PR. **Não** use
`POST …/pulls/<n>/reviews`: o mesmo endpoint aprova e pede mudança, e o hook `pr-revisao.py` o
nega inteiro.

```sh
gh pr comment <n> --body-file resumo.md
gh api repos/{owner}/{repo}/pulls/<n>/comments --input achado-1.json
```

```json
{"body": "…", "commit_id": "<headRefOid revisado>", "path": "src/a.ts", "line": 42, "side": "RIGHT"}
```

- `side`: `RIGHT` para linha adicionada ou de contexto, `LEFT` para removida. Intervalo:
  `start_line` e `start_side`, com `line` na última linha. Não use `position` (offset no diff, em
  desuso).
- Linha fora do hunk falha com 422: o achado vai só no resumo.

## Falhas

- CLI ausente ou sem autenticação: diga qual e pare a parte remota; revisão local do diff só se a
  branch existir no git local, marcada **parcial**.
- Paginação: nunca suponha que a primeira página é tudo.
- Publicação que falhou no meio: liste o que saiu e o que não saiu.
