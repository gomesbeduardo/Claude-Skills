#!/bin/sh
# PreToolUse (Write|Edit|NotebookEdit): a pasta .noite/ é só do modo noite (spec 004 R-08).
# Fora do modo noite (CLAUDE_NOITE != 1), nega escrever em qualquer caminho com /.noite/.
# Bash não é coberto (falha aberta). Payload ilegível passa.
[ "$CLAUDE_NOITE" = "1" ] && exit 0
input=$(cat)
caminho=$(printf '%s' "$input" | jq -r '(.tool_input | objects | (.file_path // .notebook_path)) // ""' 2>/dev/null)
case "$caminho" in
  */.noite/*)
    echo "a pasta .noite/ é só do modo noite. Handoff de dia vai no ESTADO-SESSAO.md, rascunho no scratchpad da sessão e documento em docs/." >&2
    exit 2
    ;;
esac
exit 0
