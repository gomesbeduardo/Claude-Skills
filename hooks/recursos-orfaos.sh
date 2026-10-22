#!/usr/bin/env bash
# SessionStart: limpa órfãos e aponta sessões velhas (CLAUDE.md global § Processos e memória).
# Órfão é processo aberto por uma sessão do Claude (tem CLAUDE_PID no ambiente) cuja sessão já
# morreu. Esses são encerrados (TERM, e KILL 3 s depois). Processo de sessão viva nunca é tocado,
# nem o próprio `claude`, nem serviço do systemd. Sessões do Claude abertas há mais de 24 h só são listadas, para o
# responsável fechar. Registro em ~/.cache/claude-lembrete/recursos.log.
dir="${XDG_CACHE_HOME:-$HOME/.cache}/claude-lembrete"
mkdir -p "$dir" 2>/dev/null
log="$dir/recursos.log"
cat >/dev/null

mortos=()
nomes=()
for p in /proc/[0-9]*; do
  pid=${p#/proc/}
  [ "$pid" = "$$" ] || [ ! -r "$p/environ" ] && continue
  dono=$(tr '\0' '\n' <"$p/environ" 2>/dev/null | sed -n 's/^CLAUDE_PID=//p' | head -1)
  [ -n "$dono" ] || continue
  nome=$(cat "$p/comm" 2>/dev/null)
  [ "$nome" = "claude" ] && continue
  [ -d "/proc/$dono" ] && continue
  # Serviço do systemd (ex.: gnome-shell-vigia) é de propósito e nunca é órfão.
  grep -Eq '\.service$' "$p/cgroup" 2>/dev/null && continue
  rss=$(awk '/^VmRSS:/ { printf "%d", $2 / 1024 }' "$p/status" 2>/dev/null)
  idade=$(ps -o etime= -p "$pid" 2>/dev/null | tr -d ' ')
  linha=$(tr '\0' ' ' <"$p/cmdline" 2>/dev/null | cut -c1-80)
  kill -TERM "$pid" 2>/dev/null || continue
  mortos+=("$pid")
  nomes+=("${linha:-$nome} (${idade}, ${rss:-0} MB)")
done
if [ ${#mortos[@]} -gt 0 ]; then
  sleep 3
  for pid in "${mortos[@]}"; do kill -0 "$pid" 2>/dev/null && kill -KILL "$pid" 2>/dev/null; done
  { printf '%s encerrados %d órfãos:\n' "$(date '+%F %T')" ${#mortos[@]}; printf '  %s\n' "${nomes[@]}"; } >>"$log"
fi

velhas=()
for pid in $(pgrep -x claude); do
  seg=$(ps -o etimes= -p "$pid" 2>/dev/null | tr -d ' ')
  [ -n "$seg" ] && [ "$seg" -gt 86400 ] || continue
  velhas+=("PID ${pid}, aberta há $(( seg / 86400 )) dia(s), em $(readlink "/proc/$pid/cwd" 2>/dev/null)")
done

[ ${#mortos[@]} -eq 0 ] && [ ${#velhas[@]} -eq 0 ] && exit 0
msg=""
if [ ${#mortos[@]} -gt 0 ]; then
  msg="Encerrei ${#mortos[@]} processo(s) órfão(s) de sessões do Claude que já tinham fechado: $(printf '%s; ' "${nomes[@]}")"
fi
if [ ${#velhas[@]} -gt 0 ]; then
  msg="${msg}${msg:+ }Há ${#velhas[@]} sessão(ões) do Claude aberta(s) há mais de 24 h, ocupando memória: $(printf '%s; ' "${velhas[@]}")feche as que não usa."
fi
jq -n --arg m "$msg" '{systemMessage:$m, hookSpecificOutput:{hookEventName:"SessionStart",additionalContext:("Process report from SessionStart (already shown to the user): " + $m + " Do not kill other Claude sessions yourself.")}}'
exit 0
