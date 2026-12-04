#!/usr/bin/env bash
# Statusline global do Claude Code — modelo, contexto, git e limites 5h/7d.
# Recebe o JSON de status no stdin. Requer: jq.
# Instalado por Claude em 2026-07-06. Editar aqui reflete em todos os projetos.

# printf/bc usam ponto decimal; força C para não quebrar em locale pt_BR.
export LC_ALL=C LC_NUMERIC=C

input=$(cat)

# --- helpers ------------------------------------------------------------
# barra de progresso de 10 segmentos: ● cheio, ○ vazio
bar() {
  local pct=$1 filled i out=""
  filled=$(printf '%.0f' "$(echo "$pct / 10" | bc -l 2>/dev/null || echo 0)")
  [ "$filled" -gt 10 ] 2>/dev/null && filled=10
  [ -z "$filled" ] && filled=0
  for ((i = 0; i < 10; i++)); do
    if [ "$i" -lt "$filled" ]; then out+="●"; else out+="○"; fi
  done
  printf '%s' "$out"
}

# hora local HH:MM a partir de unix-seconds
hhmm() { date -d "@$1" +%H:%M 2>/dev/null; }

# dia-da-semana pt-BR (3 letras) + HH:MM a partir de unix-seconds
wday_hhmm() {
  local dow
  dow=$(date -d "@$1" +%u 2>/dev/null) # 1=seg ... 7=dom
  local -a nomes=(seg ter qua qui sex sáb dom)
  printf '%s %s' "${nomes[$((dow - 1))]}" "$(date -d "@$1" +%H:%M 2>/dev/null)"
}

# número em k com vírgula decimal (ex.: 327,7k)
tok_k() { printf '%.1fk' "$(echo "scale=1; $1 / 1000" | bc -l)" | sed 's/\./,/'; }

# --- extração dos campos ------------------------------------------------
model=$(echo "$input" | jq -r '.model.display_name // "Claude"')
ctx_size=$(echo "$input" | jq -r '.context_window.context_window_size // empty')
ctx_pct=$(echo "$input"  | jq -r '.context_window.used_percentage // empty')
cwd=$(echo "$input"      | jq -r '.workspace.current_dir // .cwd // empty')

f5_pct=$(echo "$input"   | jq -r '.rate_limits.five_hour.used_percentage // empty')
f5_reset=$(echo "$input" | jq -r '.rate_limits.five_hour.resets_at // empty')
d7_pct=$(echo "$input"   | jq -r '.rate_limits.seven_day.used_percentage // empty')
d7_reset=$(echo "$input" | jq -r '.rate_limits.seven_day.resets_at // empty')

# --- monta a linha ------------------------------------------------------
out="$model"

# rótulo de janela de contexto (1M/200k) + uso
if [ -n "$ctx_size" ]; then
  if [ "$ctx_size" -ge 1000000 ] 2>/dev/null; then out+=" (1M context)"; fi
  size_k=$((ctx_size / 1000))
  # Tokens reais = input + cache_creation + cache_read do current_usage. O used_percentage do
  # Claude Code é sobre a janela efetiva (~400k, onde a compactação automática dispara), não
  # sobre o context_window_size; multiplicar um pelo outro inflava o número 2,5x (04/12).
  used_tok=$(echo "$input" | jq -r '.context_window.current_usage // empty | ((.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0))')
  if [ -n "$ctx_pct" ]; then
    used_pct_i=$(printf '%.0f' "$ctx_pct")
    if [ -n "$used_tok" ] && [ "$used_tok" -gt 0 ] 2>/dev/null; then
      out+=" ctx: $(tok_k "$used_tok") (${used_pct_i}% até compactar)"
    else
      out+=" ctx: ${used_pct_i}% até compactar"
    fi
  fi
fi

# git branch
if [ -n "$cwd" ] && git -C "$cwd" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  branch=$(git -C "$cwd" branch --show-current 2>/dev/null)
  [ -n "$branch" ] && out+=" git:${branch}"
fi

# limite 5h
if [ -n "$f5_pct" ]; then
  p=$(printf '%.0f' "$f5_pct")
  out+=" 5h: $(bar "$f5_pct") ${p}%"
  [ -n "$f5_reset" ] && out+=" (resets $(hhmm "$f5_reset"))"
fi

# limite 7d
if [ -n "$d7_pct" ]; then
  p=$(printf '%.0f' "$d7_pct")
  out+=" | 7d: $(bar "$d7_pct") ${p}%"
  [ -n "$d7_reset" ] && out+=" (resets $(wday_hhmm "$d7_reset"))"
fi

printf '%s' "$out"
