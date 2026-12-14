#!/bin/sh
# UserPromptSubmit: em mensagem de desenvolvimento, lembra o Opus, numa linha só, de seguir a
# skill time-de-agentes (e a review-pr antes do PR/MR). O time e as regras moram na skill, não aqui.
# Prompts que não são de dev passam.
# O par dela é time-de-agentes-edicao.sh, que lembra de novo em cada edição de código.
# Em qualquer mensagem (de dev ou não): se o contexto da sessão passou do teto (300 mil
# tokens, skill time-de-agentes § Sessões), avisa a sessão e o responsável.
input=$(cat)
prompt=$(printf '%s' "$input" | jq -r '.prompt // ""' 2>/dev/null)
transcript=$(printf '%s' "$input" | jq -r '.transcript_path // ""' 2>/dev/null)

teto=300000
ctx=0
if [ -n "$transcript" ] && [ -f "$transcript" ]; then
  ctx=$(tail -n 400 "$transcript" 2>/dev/null | grep '"usage"' \
    | jq -r 'select(.type == "assistant" and .message.usage != null) | .message.usage | ((.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))' 2>/dev/null \
    | tail -n 1)
  case "$ctx" in ''|*[!0-9]*) ctx=0 ;; esac
fi
aviso=""
# Modo noite (skill modo-noite): sem aviso do teto de contexto; a regra das 2 compactações vale no lugar.
if [ "$CLAUDE_NOITE" != "1" ] && [ "$ctx" -gt "$teto" ]; then
  mil=$(( ctx / 1000 ))
  aviso="SESSION CONTEXT ${mil}k > 300k ceiling (skill time-de-agentes § Sessões): finish only the current step, write the handoff, and ask the user for /clear before starting anything new. "
fi

so_aviso() {
  [ -n "$aviso" ] || exit 0
  jq -n --arg a "$aviso" --arg m "Contexto da sessão em ${mil} mil tokens (teto 300 mil): feche o passo atual, grave o handoff e faça /clear." \
    '{systemMessage: $m, hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $a}}'
  exit 0
}

[ "$CLAUDE_NOITE" = "1" ] || printf '%s' "$prompt" | grep -qiE 'implement|desenvolv|cri[ae]r?\b|constru|codar|\bcod[ae]\b|programa|feature|fatia|etapa|corrig|\bfix|\bbug|refator|adicion|continu|\bbuild|teste|\btdd\b|componente|endpoint|p[aá]gina' || so_aviso

if [ "$CLAUDE_NOITE" = "1" ]; then
  lembrete="NIGHT MODE (skill modo-noite): nobody is watching this session. Never use AskUserQuestion or wait for the user; write every decision you need as a pendência in ${NOITE_MD:-docs/noite.md} as the skill says, then continue with what does not depend on it. Code only through the worker subagent (TDD). Business rules are never presumed. End the session with the NOITE_STATUS block."
else
  lembrete="Pedido de desenvolvimento: siga a skill \`time-de-agentes\` (carregue se não estiver no contexto) e, antes de abrir PR/MR, a \`review-pr\`."
fi

if [ -n "$aviso" ]; then
  jq -n --arg c "$aviso$lembrete" --arg m "Contexto da sessão em ${mil} mil tokens (teto 300 mil): feche o passo atual, grave o handoff e faça /clear." \
    '{systemMessage: $m, hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $c}}'
else
  jq -n --arg c "$lembrete" '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $c}}'
fi
