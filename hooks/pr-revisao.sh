#!/bin/sh
# PreToolUse (Bash) — portão de PR (gh) e MR (glab). A lógica está em pr-revisao.py (docstring
# explica as regras). Sem python3, ou se o .py quebrar (erro de sintaxe, exceção fora do
# tratamento), nega por segurança todo comando que cite gh, glab, git ou curl — nunca libera em
# silêncio; se a própria checagem de reserva falhar, nega também.
input=$(cat)
nega() {
  printf '%s\n' "{\"hookSpecificOutput\":{\"hookEventName\":\"PreToolUse\",\"permissionDecision\":\"deny\",\"permissionDecisionReason\":\"Portão de PR indisponível ($1): comando com gh, glab, git ou curl bloqueado. Avise o responsável.\"}}"
  exit 0
}
nega_sensivel() {
  # O input é JSON: \n, \t e \r viram espaço; barras e aspas saem (g\h, "g"h viram gh).
  # Só o comando, se der para extrair; senão o JSON inteiro (nega a mais, nunca a menos).
  alvo=$(printf '%s' "$input" | jq -r '.tool_input.command // empty' 2>/dev/null) || alvo=""
  [ -z "$alvo" ] && alvo=$input
  norm=$(printf '%s' "$alvo" | sed 's/\\[nrt]/ /g' | tr -d "\\\\\"'") || nega "$1; checagem de reserva falhou"
  [ -n "$input" ] && [ -z "$norm" ] && nega "$1; checagem de reserva falhou"
  printf '%s' "$norm" | grep -qE '(^|[^[:alnum:]_.-])(gh|glab|git|curl|wget)([^[:alnum:]_.-]|$)'
  rc=$?
  [ "$rc" -eq 1 ] && exit 0
  nega "$1"
}
command -v python3 >/dev/null 2>&1 || nega_sensivel "sem python3"
out=$(printf '%s' "$input" | python3 -I "$HOME/.claude/hooks/pr-revisao.py" 2>/dev/null) || nega_sensivel "erro no pr-revisao.py"
[ -n "$out" ] && printf '%s\n' "$out"
exit 0
