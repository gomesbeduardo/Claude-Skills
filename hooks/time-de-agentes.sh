#!/bin/sh
# UserPromptSubmit: em mensagem de desenvolvimento, lembra o Opus de seguir a skill
# time-de-agentes. Prompts que não são de dev passam. Economia de tokens sem perder a regra:
# lembrete completo no 1º pedido de dev da sessão e a cada 8; nos outros, uma linha só.
# (Uma vez por sessão só não bastava — a sessão esquecia depois do primeiro pedido.)
# O par dela é time-de-agentes-edicao.sh, que lembra de novo em cada edição de código.
# Em qualquer mensagem (de dev ou não): se o contexto da sessão passou do teto (300 mil
# tokens, skill time-de-agentes § Sessões), avisa a sessão e o responsável.
input=$(cat)
prompt=$(printf '%s' "$input" | jq -r '.prompt // ""' 2>/dev/null)
sessao=$(printf '%s' "$input" | jq -r '.session_id // "sem-sessao"' 2>/dev/null | tr -cd 'A-Za-z0-9_-')
[ -n "$sessao" ] || sessao=sem-sessao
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

dir="${XDG_CACHE_HOME:-$HOME/.cache}/claude-lembrete"
mkdir -p "$dir" 2>/dev/null
n=$(( $(cat "$dir/$sessao" 2>/dev/null || echo 0) + 1 ))
printf '%s' "$n" > "$dir/$sessao" 2>/dev/null
find "$dir" -type f -mtime +7 -delete 2>/dev/null

if [ "$CLAUDE_NOITE" = "1" ]; then
  lembrete="NIGHT MODE (skill modo-noite): nobody is watching this session. Never use AskUserQuestion or wait for the user; write every decision you need as a pendência in ${NOITE_MD:-docs/noite.md} as the skill says, then continue with what does not depend on it. Code only through the worker subagent (TDD). Business rules are never presumed. End the session with the NOITE_STATUS block."
elif [ $(( (n - 1) % 8 )) -ne 0 ]; then
  lembrete="Dev request: follow skills time-de-agentes and review-pr (Fable only for high risk, only the worker codes, max two reviews, advisor tool is off by default and, only if the user turned it on, once per delivery after the plan and before the first worker brief, final answer per CLAUDE.md § Respostas)."
else
  lembrete="Dev request: follow skill \`time-de-agentes\` (load it if not in context) and \`review-pr\` at the end. Acceptance criteria first. Volume to Sonnet subagents: explorer (wide reads), worker (the only one who writes code; TDD, ~40 tool calls max), researcher (external docs). You grill by modal (one decision per question, recommendation first), plan, check each worker diff, and code sensitive areas only with the user's ok. Fable only for high risk (business rule, calculation, data, sensitive area). Specs: spec-writer (Fable) for rule/calculation/data model, you for screen/UI/process; no reviewer agent, the user approves before code. Lean pipeline (19/10), at most two reviews per delivery: common PR/MR with code gets one final review by code-reviewer (Opus); high-risk PR/MR gets the final review by pr-reviewer (code-reviewer on Fable), preceded by one code-reviewer (Opus) pass on the whole diff only when there are 2+ slices. No spec/doc/slice/fix-round reviews; findings are fixed by the implementer with a test and checked by you via diff. PR/MR without code: no reviewer agent. The advisor tool is off by default (the user turns it on and picks the model); only when it is on, it is called once per delivery, after the plan and before the first worker brief (single small UI slices skip it); never for orientation, questions, specs, docs or the final 'done', since the final review is the gate. The advisor-opus agent only for very long multi-stage tasks without PR/MR. Briefs in English, complete the first time, quoting the spec/plan excerpt. Sessions: ~300k context ceiling, then handoff and /clear."
fi

if [ -n "$aviso" ]; then
  jq -n --arg c "$aviso$lembrete" --arg m "Contexto da sessão em ${mil} mil tokens (teto 300 mil): feche o passo atual, grave o handoff e faça /clear." \
    '{systemMessage: $m, hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $c}}'
else
  jq -n --arg c "$lembrete" '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $c}}'
fi
