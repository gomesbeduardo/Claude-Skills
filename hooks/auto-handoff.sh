#!/bin/sh
# PostToolUse: handoff automático. Depois de cada ferramenta, lê o contexto da última resposta
# (input + cache_creation + cache_read, no transcript). Ao passar do teto (300 mil tokens,
# skill time-de-agentes § Sessões), manda a sessão gravar o handoff agora e pedir o /clear.
# Avisa uma vez enquanto o contexto está acima do teto (marcador em
# ~/.cache/claude-lembrete/handoff-<sessão>); quando o contexto volta para baixo do teto
# (compactação), o marcador é apagado e o aviso pode voltar. Daí em diante o
# time-de-agentes.sh (UserPromptSubmit) repete o aviso a cada mensagem.
# 04/12/2026: teto de 350 para 300 mil. A compactação automática do Claude Code dispara perto
# de 368 mil e cortava o handoff no meio (sessões c817c852 e e8918e22, 03/12).
[ "$CLAUDE_NOITE" = "1" ] && exit 0  # modo noite: a regra das 2 compactações substitui o handoff
teto=300000
input=$(cat)
sessao=$(printf '%s' "$input" | jq -r '.session_id // ""' 2>/dev/null | tr -cd 'A-Za-z0-9_-')
transcript=$(printf '%s' "$input" | jq -r '.transcript_path // ""' 2>/dev/null)
[ -n "$sessao" ] && [ -f "$transcript" ] || exit 0
dir="${XDG_CACHE_HOME:-$HOME/.cache}/claude-lembrete"
marca="$dir/handoff-$sessao"
ctx=$(tail -n 400 "$transcript" 2>/dev/null | grep '"usage"' \
  | jq -r 'select(.type == "assistant" and .message.usage != null) | .message.usage | ((.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))' 2>/dev/null \
  | tail -n 1)
case "$ctx" in ''|*[!0-9]*) exit 0 ;; esac
if [ "$ctx" -le "$teto" ]; then
  rm -f "$marca" 2>/dev/null  # voltou para baixo do teto (compactação): o aviso pode voltar
  exit 0
fi
[ -f "$marca" ] && exit 0
mkdir -p "$dir" 2>/dev/null && : > "$marca"
mil=$(( ctx / 1000 ))
jq -n --arg m "Contexto em ${mil} mil (teto 300 mil): a sessão vai gravar o handoff agora; depois faça /clear." \
  --arg c "AUTO-HANDOFF: session context is ${mil}k, over the 300k ceiling (skill time-de-agentes § Sessões). Claude Code auto-compaction fires near 368k and would cut the handoff short, so do this before anything else: finish only the tool step in progress (no new work, no new subagents), then write the handoff in the project's state file (e.g. ESTADO-SESSAO.md, this session's section, replacing what is already done or recorded elsewhere instead of appending; if the project has none, in the session scratchpad) with goal, state, files, failed attempts and next steps. Then tell the user, in Portuguese, where the handoff is and ask for /clear; the next session starts from it." \
  '{systemMessage: $m, hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $c}}'
exit 0
