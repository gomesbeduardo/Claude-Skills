---
id: worktrees
title: "Worktrees (fase 0 de toda tarefa de código)"
group: ci
doc: git-workflow
toggle: ci-cd
order: 61
placeholders: []
---

## Worktrees (fase 0 de toda tarefa de código)

Worktree dedicada é o **primeiro passo de qualquer tarefa que toque código** — antes da primeira edição de arquivo, sempre. Isola a working tree quando outros agentes/processos trabalham em paralelo e mantém a raiz limpa.

A regra é da **fase**, não de uma skill ou ferramenta específica: qualquer fluxo que chegue à edição de código herda isso, inclusive um que entre no projeto depois desta linha ser escrita. Não amarre a regra a uma lista de skills — a lista envelhece e o furo passa despercebido.

### Quem cria

Quem cria, bootstrapa e remove worktree é o **gerenciador de worktrees do ambiente** (o app/CLI que orquestra os agentes) — não `git worktree add` na mão, que nasce fora do rastreio e sem bootstrap. Duas formas:

- **Padrão — criar já com o agente dentro.** Vale mesmo quando é você que vai conduzir o trabalho: o terminal criado pelo gerenciador nasce vinculado à worktree, então UI e diretório concordam.
- **Exceção — criar vazia e mover a sessão pra dentro.** Só quando o contexto da conversa em curso é caro de perder. Custo: o vínculo da aba é definido na criação e normalmente **não** dá pra mudar depois — a aba continua agrupada no workspace de origem, enquanto git e os comandos que resolvem por diretório já apontam pra worktree certa.

Três coisas devem ser **config do repo no gerenciador**, não argumento digitado a cada vez:

| Config | Valor | Por quê |
| --- | --- | --- |
| base ref | tronco de integração, do remoto (`origin/<tronco>`) | branchar do tronco evita conflito sistemático no PR; do remoto evita partir de base velha |
| nome da branch | gerado na criação | não renomear depois: cleanup e card da tarefa casam por nome de branch |
| hook de setup | `./scripts/setup-worktree.sh` | bootstrap sem passo manual (abaixo) |

**Atenção ao nome gerado:** gerenciadores costumam prefixar a branch (ex.: `<git-username>/<nome-da-worktree>`). Se o auto-delete remoto filtrar por prefixo (`feature/*`, `fix/*`…), ele para de casar e deixa de deletar em silêncio — ver § `cleanup-branch.yml`, que usa lista de protegidas em vez de lista de prefixos justamente por isso.

### Bootstrap

Worktree nova não tem `.env*` (gitignored — não vem na branch), nem `node_modules`, nem artefato gerado (client do ORM). O script abaixo resolve os três, é idempotente e **não precisa de edição por projeto**: detecta o que o repo tem. Crie como `scripts/setup-worktree.sh`, `chmod +x`, e aponte o hook de setup do gerenciador pra ele.

```bash
#!/usr/bin/env bash
# Bootstrap de worktree: copia env do checkout principal, instala deps e gera artefatos.
# Idempotente. Rodar de dentro da worktree: ./scripts/setup-worktree.sh
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
cd "$root"

# O primeiro entry de `git worktree list --porcelain` é sempre o checkout principal.
main="$(git worktree list --porcelain | awk '/^worktree /{print substr($0,10); exit}')"

if [ "$main" != "$root" ]; then
  for src in "$main"/.env*; do
    [ -e "$src" ] || continue
    case "$(basename "$src")" in *.example | *.sample | *.template) continue ;; esac
    dst="$root/$(basename "$src")"
    [ -e "$dst" ] || { cp "$src" "$dst"; echo "[setup] copiado $(basename "$src")"; }
  done
fi

# Gerenciador de pacotes pelo lockfile — install determinístico, cache primeiro.
if [ -f pnpm-lock.yaml ]; then
  pm=pnpm; install=(pnpm install --frozen-lockfile --prefer-offline); exec_=(pnpm exec); run=(pnpm run)
elif [ -f package-lock.json ]; then
  pm=npm; install=(npm ci); exec_=(npm exec --); run=(npm run)
elif [ -f yarn.lock ]; then
  pm=yarn; install=(yarn install --immutable); exec_=(yarn exec); run=(yarn run)
elif [ -f bun.lockb ]; then
  pm=bun; install=(bun install --frozen-lockfile); exec_=(bun x); run=(bun run)
else
  pm=""
fi

if [ -n "$pm" ]; then
  echo "[setup] ${install[*]}"
  "${install[@]}"
elif [ -f package.json ]; then
  echo "[setup] package.json sem lockfile — install pulado, rode na mão" >&2
fi

# Artefatos gerados: só o que o repo realmente tem.
if [ -n "$pm" ] && [ -f prisma/schema.prisma ]; then
  echo "[setup] prisma generate"
  "${exec_[@]}" prisma generate
fi

# Heurística simples: se existe script "typecheck", vale como smoke test do bootstrap.
if [ -n "$pm" ] && [ -f package.json ] && grep -q '"typecheck"' package.json; then
  echo "[setup] typecheck"
  "${run[@]}" typecheck
fi

echo "[setup] pronto."
```

**Ordem obrigatória dentro de worktree nova.** O setup roda em processo próprio e o agente pode arrancar **antes** de ele terminar. Primeiro confirme que o setup terminou (processo/aba encerrado), só então valide:

```bash
test -d node_modules && test -f .env || ./scripts/setup-worktree.sh
```

Invertido, o segundo comando dispara um install concorrente sobre o primeiro e sobra `node_modules` pela metade. E **não use presença de arquivo como prova de conclusão**: `node_modules`, `.env` e o artefato gerado aparecem antes do último passo do script.

**Otimização de install** — adicionar ao `pnpm-workspace.yaml`:

```yaml
packages:
  - "."
nodeLinker: "node-modules"
enableGlobalVirtualStore: true # symlinks pro store global — worktrees subsequentes são quase instantâneos
```

### Limpeza

Remoção é do gerenciador — apaga pasta, branch e card num passo. Duas guardas: checar `git status --porcelain` da worktree antes (o modo forçado não pergunta e descarta trabalho não commitado) e **nunca** rodar de dentro da worktree que vai ser removida. Cleanup em lote de worktrees + branches locais com PR já mergeado: § Cleanup pós-merge (módulo `cleanup-merged`, se ativo).

### Caveats

- Não rodar Docker em worktrees — Postgres/Redis ficam compartilhados via raiz.
- Workers rodam na raiz — não duplicar processo.
- `pnpm dev` em worktree funciona, mas a porta pode estar ocupada pela raiz.
- Flag `enableGlobalVirtualStore` é experimental no pnpm. Se quebrar build, remover e reinstalar volta ao estado anterior.

### Fallback manual

**Sem gerenciador o fluxo continua** — o que se perde é conveniência, não a capacidade de trabalhar. Vale separar as camadas:

| Camada | Depende do gerenciador? |
| --- | --- |
| As regras (worktree é fase 0, base = tronco remoto, esperar bootstrap, guardas da limpeza) | não — são decisões, valem em qualquer ferramenta |
| `scripts/setup-worktree.sh` | não — é bash + git puro, versionado no repo; roda por hook ou na mão |
| Comandos de criar/entrar/remover/marcar estado | **sim** — é a única camada acoplada, e mora num arquivo só |
| Card, board, lineage, agente nascendo dentro da worktree, execução automática do hook | sim — é o que você abre mão |

Numa máquina sem o gerenciador, o bootstrap deixa de ser automático (você roda o script) e o nome da branch passa a ser seu (`<tipo>/<kebab>`). Por isso o auto-delete remoto filtra por **protegidas**, não por prefixo: aceita os dois padrões de nome ao mesmo tempo, de máquinas diferentes, sem tocar em CI. A ordem obrigatória do bootstrap também deixa de ser risco — rodando na mão, o script é síncrono e não há corrida.

Comandos:

```bash
git worktree add .claude/worktrees/<nome> -b <tipo>/<kebab> origin/<tronco>
cd .claude/worktrees/<nome>
./scripts/setup-worktree.sh
git worktree remove .claude/worktrees/<nome>   # + git branch -D <branch>
```

Worktree criada assim fica **fora** do gerenciador: sem card, sem rastreio, e a limpeza automática não a conhece. Use como exceção e avise o time.
