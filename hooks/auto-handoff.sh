#!/bin/sh
# PostToolUse: handoff automático. Depois de cada ferramenta, lê o contexto da última resposta
# (input + cache_creation + cache_read, no transcript). Ao passar do teto (350 mil tokens,
# skill time-de-agentes § Sessões), manda a sessão gravar o handoff agora e pedir o /clear —
# uma vez por sessão (marcador em ~/.cache/claude-lembrete/handoff-<sessão>). Daí em diante o
# time-de-agentes.sh (UserPromptSubmit) repete o aviso a cada mensagem.
[ "$CLAUDE_NOITE" = "1" ] && exit 0  # modo noite: a regra das 2 compactações substitui o handoff aos 350 mil
teto=350000
input=$(cat)
sessao=$(printf '%s' "$input" | jq -r '.session_id // ""' 2>/dev/null | tr -cd 'A-Za-z0-9_-')
transcript=$(printf '%s' "$input" | jq -r '.transcript_path // ""' 2>/dev/null)
[ -n "$sessao" ] && [ -f "$transcript" ] || exit 0
dir="${XDG_CACHE_HOME:-$HOME/.cache}/claude-lembrete"
marca="$dir/handoff-$sessao"
[ -f "$marca" ] && exit 0
ctx=$(tail -n 400 "$transcript" 2>/dev/null | grep '"usage"' \
  | jq -r 'select(.type == "assistant" and .message.usage != null) | .message.usage | ((.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))' 2>/dev/null \
  | tail -n 1)
case "$ctx" in ''|*[!0-9]*) exit 0 ;; esac
[ "$ctx" -gt "$teto" ] || exit 0
mkdir -p "$dir" 2>/dev/null && : > "$marca"
mil=$(( ctx / 1000 ))
jq -n --arg m "Contexto em ${mil} mil (teto 350 mil): a sessão vai gravar o handoff agora; depois faça /clear." \
  --arg c "AUTO-HANDOFF: session context is ${mil}k, over the 350k ceiling (skill time-de-agentes § Sessões). Finish only the tool step in progress (do not start new work or new subagents), then write the handoff now: skill claude-mem:handoff (goal, state, files, failed attempts, next steps) and, if the project has a state file (e.g. ESTADO-SESSAO.md), update this session's section. Then tell the user, in Portuguese, where the handoff is and ask for /clear; the next session starts from it." \
  '{systemMessage: $m, hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $c}}'
exit 0
