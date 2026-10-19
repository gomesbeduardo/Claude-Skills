#!/bin/sh
# UserPromptSubmit: em mensagem de desenvolvimento, lembra o Opus de seguir a skill
# time-de-agentes. Prompts que não são de dev passam. Economia de tokens sem perder a regra:
# lembrete completo no 1º pedido de dev da sessão e a cada 8; nos outros, uma linha só.
# (Uma vez por sessão só não bastava — a sessão esquecia depois do primeiro pedido.)
# O par dela é time-de-agentes-edicao.sh, que lembra de novo em cada edição de código.
# Em qualquer mensagem (de dev ou não): se o contexto da sessão passou do teto (350 mil
# tokens, skill time-de-agentes § Sessões), avisa a sessão e o responsável.
input=$(cat)
prompt=$(printf '%s' "$input" | jq -r '.prompt // ""' 2>/dev/null)
sessao=$(printf '%s' "$input" | jq -r '.session_id // "sem-sessao"' 2>/dev/null | tr -cd 'A-Za-z0-9_-')
[ -n "$sessao" ] || sessao=sem-sessao
transcript=$(printf '%s' "$input" | jq -r '.transcript_path // ""' 2>/dev/null)

teto=350000
ctx=0
if [ -n "$transcript" ] && [ -f "$transcript" ]; then
  ctx=$(tail -n 400 "$transcript" 2>/dev/null | grep '"usage"' \
    | jq -r 'select(.type == "assistant" and .message.usage != null) | .message.usage | ((.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))' 2>/dev/null \
    | tail -n 1)
  case "$ctx" in ''|*[!0-9]*) ctx=0 ;; esac
fi
aviso=""
if [ "$ctx" -gt "$teto" ]; then
  mil=$(( ctx / 1000 ))
  aviso="SESSION CONTEXT ${mil}k > 350k ceiling (skill time-de-agentes § Sessões): finish only the current step, write the handoff, and ask the user for /clear before starting anything new. "
fi

so_aviso() {
  [ -n "$aviso" ] || exit 0
  jq -n --arg a "$aviso" --arg m "Contexto da sessão em ${mil} mil tokens (teto 350 mil): feche o passo atual, grave o handoff e faça /clear." \
    '{systemMessage: $m, hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $a}}'
  exit 0
}

printf '%s' "$prompt" | grep -qiE 'implement|desenvolv|cri[ae]r?\b|constru|codar|\bcod[ae]\b|programa|feature|fatia|etapa|corrig|\bfix|\bbug|refator|adicion|continu|\bbuild|teste|\btdd\b|componente|endpoint|p[aá]gina' || so_aviso

dir="${XDG_CACHE_HOME:-$HOME/.cache}/claude-lembrete"
mkdir -p "$dir" 2>/dev/null
n=$(( $(cat "$dir/$sessao" 2>/dev/null || echo 0) + 1 ))
printf '%s' "$n" > "$dir/$sessao" 2>/dev/null
find "$dir" -type f -mtime +7 -delete 2>/dev/null

if [ $(( (n - 1) % 8 )) -ne 0 ]; then
  lembrete="Dev request: follow skills time-de-agentes and review-pr (roles, spec first with acceptance tests, local x remote sync, English briefs, closed scope before dispatch, briefs quote the PRD/plan excerpt, auto-fix loop for critical/high/medium, reviewer seals, forge by origin, final answer per CLAUDE.md § Respostas)."
else
  lembrete="Dev request: follow skill \`time-de-agentes\` (load it if not in context) and \`review-pr\` at the end. Volume to Sonnet subagents: explorer (wide reads), worker (safe-area slices, TDD, ~40 tool calls max), researcher (external docs). You (Opus) grill by modal (AskUserQuestion, one decision per question, recommendation first), plan, and code sensitive areas only. Before spec or plan: git fetch and compare touched docs and forge issues local x remote. Spec/ADR for business rule, calculation or data model: spec-writer (Fable); all other specs/ADRs: you. Every spec has concrete acceptance tests (they go into the worker brief), self-review, then reviewer-sonnet (spec mode), then the user approves. Visual review is yours. Briefs to subagents in English and complete the first time: closed scope (a new request while a worker runs becomes the next slice, not a SendMessage), quote the PRD/plan/spec excerpt instead of telling it to read the whole document. Everything for the user, PR/MR and project docs in Portuguese. Path reviews by risk: reviewer-opus (sensitive code incl. yours, business rule, calculation, PR gate); reviewer-sonnet (spec mode, docs, normal slices, small fix rounds); text-only fix rounds: you, by grep. High-risk PR with 1-2 slices and no sensitive area skips slice review (pr-reviewer reads the whole diff). Critical/high/medium findings: auto-fix loop (implementer fixes with one test per finding and the full suite, the same path reviewer re-reviews BASE..HEAD only, max 3 rounds, then the user); low = recommendation. Final PR review once: pr-reviewer (Fable) if high risk, else reviewer-opus; it is the delivery's quality gate. Seals: revisado-por-fable, revisado-por-opus, revisado-por-sonnet; merge of an important PR only with revisado-por-humano, put by the user only. PR/MR in company format, ending with forge changes. Fable is scarce (weekly limit) and belongs to spec and pre-PR: spec-writer only for business rule, calculation or data model specs/ADRs; pr-reviewer only for high-risk PRs; advisor (Fable) only before declaring done a long HIGH-RISK task that does NOT end in a PR/MR with final review. Big or medium plans, the same error a 3rd time, tie-breaks and the done-check of a common-risk long task without PR: advisor-opus. Worker/explorer briefs quote the PRD/plan excerpt; spec-writer and reviewers still read the decisions and the spec. Sessions: max ~350k context (auto-handoff hook fires there), then handoff and /clear; at most 2 dev sessions (back, UI) plus 1 for adjustments, coordinated through the project state file, not messages. Acceptance criteria before executing; full brief first time with the absolute worktree path."
fi

if [ -n "$aviso" ]; then
  jq -n --arg c "$aviso$lembrete" --arg m "Contexto da sessão em ${mil} mil tokens (teto 350 mil): feche o passo atual, grave o handoff e faça /clear." \
    '{systemMessage: $m, hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $c}}'
else
  jq -n --arg c "$lembrete" '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $c}}'
fi
