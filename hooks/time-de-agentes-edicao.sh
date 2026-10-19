#!/bin/bash
# PreToolUse (Write|Edit|MultiEdit|NotebookEdit) — trava da skill time-de-agentes.
#
# A sessão principal (Opus) só edita CÓDIGO nos caminhos que o projeto declara em
# `.claude/time-de-agentes.json` → "opusCodaDireto". Fora deles a edição é NEGADA e o motivo
# manda delegar ao worker. Subagentes (worker, explorer…) passam sempre: é o trabalho deles.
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

# Dentro de um subagente o input traz agent_id.
[ -n "$(jq -r '.agent_id // empty' <<<"$input")" ] && exit 0

arquivo=$(jq -r '.tool_input.file_path // .tool_input.notebook_path // empty' <<<"$input")
[ -z "$arquivo" ] && exit 0

case "$arquivo" in
  *.ts|*.tsx|*.js|*.jsx|*.mjs|*.cjs|*.css|*.scss|*.py|*.go|*.rs|*.sql|*.sh|*.prisma|*.vue|*.svelte|*.astro|*.ipynb) ;;
  *) exit 0 ;;
esac

# Sobe a partir do arquivo até achar a config do projeto.
dir=$(dirname "$arquivo")
config=""
while [ "$dir" != "/" ] && [ -n "$dir" ]; do
  if [ -f "$dir/.claude/time-de-agentes.json" ]; then config="$dir/.claude/time-de-agentes.json"; break; fi
  [ -d "$dir/.git" ] && break   # chegou na raiz do repo sem config
  dir=$(dirname "$dir")
done

saida() { # $1 = allow|deny, $2 = texto
  if [ "$1" = deny ]; then
    jq -n --arg r "$2" '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $r}}'
  else
    jq -n --arg r "$2" '{hookSpecificOutput: {hookEventName: "PreToolUse", additionalContext: $r}}'
  fi
  exit 0
}

if [ -z "$config" ]; then
  [ -d "$dir/.git" ] || exit 0   # não é projeto: scratchpad, ~/.claude etc.
  saida allow "time-de-agentes: este projeto não tem .claude/time-de-agentes.json, então a trava não está ativa. Você (Opus, sessão principal) vai editar $arquivo: só faça direto se for área sensível; senão delegue ao worker. Configure a trava (skill time-de-agentes § Trava por projeto)."
fi

raiz=$(dirname "$(dirname "$config")")
rel=${arquivo#"$raiz"/}

while IFS= read -r padrao; do
  [ -z "$padrao" ] && continue
  if [[ "$padrao" == *"*"* ]]; then
    # shellcheck disable=SC2053
    [[ "$rel" == $padrao ]] && exit 0
  else
    [ "$rel" = "$padrao" ] && exit 0
  fi
done < <(jq -r '.opusCodaDireto[]? // empty' "$config")

saida deny "time-de-agentes: $rel não está em opusCodaDireto ($config). A sessão principal não coda fora das áreas sensíveis — mande esta fatia para o worker com o brief da skill (objetivo, arquivos, travas, pronto quando, devolva, commit) e revise o diff. Se o arquivo DEVE ser seu, o responsável acrescenta o caminho à config."
