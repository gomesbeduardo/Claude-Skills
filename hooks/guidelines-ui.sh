#!/usr/bin/env bash
# Lembra de rodar a skill web-design-guidelines antes de abrir PR (gh) ou MR (glab) que mexe em tela.
# Não bloqueia: só injeta o lembrete no contexto quando o diff contra a base tem .tsx/.jsx/.css fora de testes.
entrada=$(cat)
cmd=$(printf '%s' "$entrada" | jq -r '.tool_input.command // empty')
cwd=$(printf '%s' "$entrada" | jq -r '.cwd // empty')
printf '%s' "$cmd" | grep -Eq '(^|[;&|[:space:]])(gh[[:space:]]+pr[[:space:]]+create|glab[[:space:]]+mr[[:space:]]+create)' || exit 0
[ -n "$cwd" ] && cd "$cwd" 2>/dev/null
# Diretório informado no próprio comando (ex.: cd /caminho && gh pr create ...)
dir=$(printf '%s' "$cmd" | sed -nE 's/^[[:space:]]*cd[[:space:]]+([^;&[:space:]]+).*/\1/p' | head -1)
[ -n "$dir" ] && cd "$dir" 2>/dev/null
git rev-parse --git-dir >/dev/null 2>&1 || exit 0
if printf '%s' "$cmd" | grep -q 'glab'; then op='--target-branch|-b'; else op='--base|-B'; fi
base=$(printf '%s' "$cmd" | sed -nE "s/.*[[:space:]]($op)[[:space:]=]+([^[:space:]]+).*/\\2/p" | head -1)
[ -z "$base" ] && base=staging
ref=""
for r in "origin/$base" "gitlab/$base" "$base"; do
  git rev-parse --verify -q "$r" >/dev/null && { ref=$r; break; }
done
[ -z "$ref" ] && exit 0
telas=$(git diff --name-only "$ref"...HEAD 2>/dev/null | grep -E '\.(tsx|jsx|css)$' | grep -vE '(\.test\.|\.spec\.|/e2e/|__tests__)' | head -20)
[ -z "$telas" ] && exit 0
lista=$(printf '%s' "$telas" | paste -sd, - | sed 's/,/, /g')
jq -n --arg l "$lista" '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:("Esta PR/MR mexe em tela (" + $l + "). Antes de abrir, rode a skill web-design-guidelines nesses arquivos e cite o resultado na seção Evidências do corpo. Se já rodou nesta PR, siga.")}}'
