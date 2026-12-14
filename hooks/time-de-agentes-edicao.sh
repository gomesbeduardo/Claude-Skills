#!/bin/bash
# PreToolUse (Write|Edit|MultiEdit|NotebookEdit) — trava da skill time-de-agentes.
#
# A sessão principal (Opus) só edita CÓDIGO nos caminhos que o projeto declara em
# `.claude/time-de-agentes.json` → "opusCodaDireto". Fora deles a edição é NEGADA e o motivo
# manda delegar ao worker. Subagentes (worker, explorer…) editam, menos em área sensível:
# `.env*`, lockfiles, package.json, `.github/`, `.gitlab*`, `migrations` e `auth` (estes dois só
# fora de .md/.mdx/.txt/.rst; `author` passa) e os globs de "sensivel" na mesma config. O
# `revisor-seguranca` não edita nada. Subagente também não escreve `.git`, nem `.claude/
# time-de-agentes.json`, `settings.json` ou `settings.local.json`, e a raiz dele é o toplevel do
# git (só a config da raiz vale; sem git, a config mais próxima, ignorando marcadores `.git`).
#
#   - Arquivo que não é código (.md, .json, .yml…)        → passa.
#   - Arquivo fora de um projeto com a config              → passa (~/.claude, scratchpad…).
#   - Projeto com código mas SEM a config                  → passa com lembrete, e pede para
#                                                            configurar (skill time-de-agentes
#                                                            § Trava por projeto).
#
# Padrões: relativos à raiz do projeto (a pasta que contém `.claude/`). Sem `*` = caminho
# literal (colchetes como `[lang]` valem literalmente). Com `*` = glob do bash, em que `*`
# também atravessa `/` — `functions/*` cobre `functions/a/b.ts`.
input=$(cat)

negar() { # $1 = motivo
  jq -n --arg r "$1" '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $r}}'
  exit 0
}

casa() { # $1 = caminho relativo, $2 = padrão (sem * é literal; com * é glob em que * cruza /)
  if [[ "$2" == *"*"* ]]; then
    # shellcheck disable=SC2053
    [[ "$1" == $2 ]]
  else
    [ "$1" = "$2" ]
  fi
}

# Sobe a partir do arquivo até achar a config do projeto; deixa `dir` na raiz do repo (ou onde parou).
acha_config() {
  dir=$(dirname "$arquivo")
  config=""
  while [ "$dir" != "/" ] && [ -n "$dir" ]; do
    if [ -f "$dir/.claude/time-de-agentes.json" ]; then config="$dir/.claude/time-de-agentes.json"; break; fi
    [ -e "$dir/.git" ] && break   # raiz do repo sem config (.git é arquivo em git worktree)
    dir=$(dirname "$dir")
  done
}

arquivo=$(jq -r '.tool_input.file_path // .tool_input.notebook_path // empty' <<<"$input")
agente=$(jq -r '.agent_id // empty' <<<"$input")
# Normaliza (.., //, ./, symlinks) antes de qualquer regra; caminho relativo parte do cwd do payload.
if [ -n "$arquivo" ]; then
  [[ "$arquivo" == /* ]] || arquivo="$(jq -r '.cwd // empty' <<<"$input")/$arquivo"
  arquivo=$(realpath -m -- "$arquivo")
fi

if [ -n "$agente" ]; then
  [ "$(jq -r '.agent_type // empty' <<<"$input")" = revisor-seguranca ] && negar "O revisor-seguranca só lê: relate o achado, quem corrige é o worker."
  [ -z "$arquivo" ] && exit 0
  msg="Área sensível: subagente não edita $arquivo. Quem coda aqui é a sessão principal, com o ok do responsável (skill time-de-agentes § Área sensível)."
  base=${arquivo##*/}
  case "$base" in
    .git|.env*|package-lock.json|npm-shrinkwrap.json|deno.lock|pnpm-lock.yaml|yarn.lock|bun.lock|bun.lockb|poetry.lock|uv.lock|Pipfile.lock|Cargo.lock|Gemfile.lock|composer.lock|go.sum|package.json) negar "$msg" ;;
  esac
  case "$arquivo" in
    */.claude/time-de-agentes.json|*/.claude/settings.json|*/.claude/settings.local.json) negar "$msg" ;;
  esac
  # Regras de segmento e substring valem para o caminho dentro do projeto, não para o absoluto.
  d=$arquivo
  while [ ! -d "$d" ]; do d=$(dirname "$d"); done
  config=""; raiz=""
  if top=$(git -C "$d" rev-parse --show-toplevel 2>/dev/null); then
    raiz=$(realpath -m -- "$top")
    [ -f "$raiz/.claude/time-de-agentes.json" ] && config="$raiz/.claude/time-de-agentes.json"
  else
    d=$(dirname "$arquivo")
    while [ "$d" != "/" ]; do   # sem git: config mais próxima, ignorando .git (pode ser falso)
      if [ -f "$d/.claude/time-de-agentes.json" ]; then config="$d/.claude/time-de-agentes.json"; raiz=$d; break; fi
      d=$(dirname "$d")
    done
    if [ -z "$config" ]; then acha_config; [ -e "$dir/.git" ] && raiz=$dir; fi
  fi
  rel=${arquivo#"$raiz"/}
  case "/$rel" in
    */.github/*|*/.gitlab*) negar "$msg" ;;
  esac
  case "$base" in
    *.md|*.mdx|*.txt|*.rst) ;;
    *)
      # "author", "authors", "authored", "authorship" não são auth (em minúsculas, Capitalizado ou
      # MAIÚSCULAS, sobre o caminho original); "authorization", "oauth" são.
      sem_autor=$(sed -E 's/author(s|ed|ship)?([^a-z]|$)/_\2/g; s/Author(s|ed|ship)?([^a-z]|$)/_\2/g; s/AUTHOR(S|ED|SHIP)?([^A-Z]|$)/_\2/g' <<<"$rel")
      sem_autor=${sem_autor,,}
      [[ "${rel,,}" == *migrations* || "$sem_autor" == *auth* ]] && negar "$msg"
      ;;
  esac
  if [ -n "$config" ]; then
    while IFS= read -r padrao; do
      [ -n "$padrao" ] && casa "$rel" "$padrao" && negar "$msg"
    done < <(jq -r '.sensivel[]? // empty' "$config")
  fi
  exit 0
fi

[ -z "$arquivo" ] && exit 0

case "$arquivo" in
  *.ts|*.tsx|*.js|*.jsx|*.mjs|*.cjs|*.css|*.scss|*.py|*.go|*.rs|*.sql|*.sh|*.prisma|*.vue|*.svelte|*.astro|*.ipynb) ;;
  *) exit 0 ;;
esac

acha_config

saida() { # $1 = allow|deny, $2 = texto
  if [ "$1" = deny ]; then
    jq -n --arg r "$2" '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $r}}'
  else
    jq -n --arg r "$2" '{hookSpecificOutput: {hookEventName: "PreToolUse", additionalContext: $r}}'
  fi
  exit 0
}

if [ -z "$config" ]; then
  [ -e "$dir/.git" ] || exit 0   # não é projeto: scratchpad, ~/.claude etc.
  saida allow "time-de-agentes: este projeto não tem .claude/time-de-agentes.json, então a trava não está ativa. Você (Opus, sessão principal) vai editar $arquivo: só faça direto se for área sensível; senão delegue ao worker. Configure a trava (skill time-de-agentes § Trava por projeto)."
fi

raiz=$(dirname "$(dirname "$config")")
rel=${arquivo#"$raiz"/}

while IFS= read -r padrao; do
  [ -z "$padrao" ] && continue
  casa "$rel" "$padrao" && exit 0
done < <(jq -r '.opusCodaDireto[]? // empty' "$config")

saida deny "time-de-agentes: $rel não está em opusCodaDireto ($config). A sessão principal não coda fora das áreas sensíveis — mande esta fatia para o worker com o brief da skill (objetivo, arquivos, travas, pronto quando, devolva, commit) e revise o diff. Se o arquivo DEVE ser seu, o responsável acrescenta o caminho à config."
