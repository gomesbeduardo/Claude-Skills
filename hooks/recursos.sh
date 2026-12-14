#!/usr/bin/env bash
# PreToolUse (Bash): trava de processos e memória (CLAUDE.md global § Processos e memória).
# Nega: (1) processo que se solta da sessão (nohup, setsid, disown, screen -d, tmux new, & solto
# sem wait no fim); (2) servidor ou watch (dev, preview, --watch, tail -f...) sem `timeout` de até
# 60 min na frente. Só avisa: memória disponível abaixo de 2 GB antes de comando pesado.
# Texto entre aspas e corpo de heredoc são ignorados, para não pegar mensagem de commit; só o
# argumento de `-c` de um shell em posição de comando (bash, sh, zsh, com caminho e flags) é conferido.
teto=3600
entrada=$(cat)
cmd=$(printf '%s' "$entrada" | jq -r '.tool_input.command // empty' 2>/dev/null)
[ -n "$cmd" ] || exit 0

# Tira corpo de heredoc.
semhd=$(printf '%s\n' "$cmd" | awk '
  fim != "" { if ($0 ~ "^[[:space:]]*" fim "[[:space:]]*$") fim = ""; next }
  { print }
  match($0, /<<-?[[:space:]]*["\x27]?[A-Za-z_][A-Za-z0-9_]*/) {
    fim = substr($0, RSTART, RLENGTH); gsub(/<<-?[[:space:]]*["\x27]?/, "", fim)
  }')
# Texto entre aspas some.
limpo=$(printf '%s\n' "$semhd" | sed -E "s/'[^']*'//g; s/\"[^\"]*\"//g")
# Argumento de `-c` de um shell em posição de comando (um nível) vira comando próprio, conferido à parte.
# Aspas viram marcadores \001N\001, então shell citado em texto não conta.
interno=$(printf '%s\n' "$semhd" | awk '
  { txt = txt $0 "\n" }
  END {
    L = length(txt); n = 0
    for (i = 1; i <= L; i++) {
      c = substr(txt, i, 1)
      if (c == "\\") { fora = fora c substr(txt, i + 1, 1); i++; continue }
      if (c == "\x27" || c == "\"") {
        for (j = i + 1; j <= L; j++) {
          d = substr(txt, j, 1)
          if (c == "\"" && d == "\\") { j++; continue }
          if (d == c) break
        }
        q[++n] = substr(txt, i + 1, j - i - 1); fora = fora "\001" n "\001"; i = j; continue
      }
      fora = fora c
    }
    esp = "[[:space:]]"
    re = "(^|[;&|(`\n])" esp "*"
    re = re "((([^[:space:];&|()]*/)?env|exec|command|[A-Za-z_][A-Za-z0-9_]*=[^[:space:]]*|timeout" esp "+[^[:space:]]+)" esp "+)*"
    re = re "([^[:space:];&|()]*/)?(ba|z)?sh(" esp "+-[A-Za-z]+)*" esp "+-[A-Za-z]*c" esp "+\001[0-9]+\001"
    while (match(fora, re)) {
      m = substr(fora, RSTART, RLENGTH); sub(/\001$/, "", m); sub(/.*\001/, "", m)
      print q[m]; fora = substr(fora, RSTART + RLENGTH)
    }
  }')
[ -z "$interno" ] || limpo+=$'\n'"$interno"

nega() {
  jq -n --arg r "$1" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$r}}'
  exit 0
}

# (1) Processo solto da sessão.
ini='(^|[;&|(`[:space:]])'
if printf '%s' "$limpo" | grep -Eq "${ini}(nohup|setsid|disown)([[:space:]]|$)|${ini}screen[[:space:]]+-[dD]|${ini}tmux[[:space:]]+new"; then
  nega "Trava de processos: nohup, setsid, disown, screen -d e tmux new deixam o processo vivo depois da sessão, comendo RAM. Use run_in_background no Bash com \`timeout\` (até 60m) na frente, e encerre o processo quando terminar."
fi
sem_e=$(printf '%s' "$limpo" | sed -E 's/&&//g; s/[0-9]*>&[0-9-]*//g; s/&>>?//g; s/<&//g; s/\|&//g')
if printf '%s' "$sem_e" | grep -q '&' && ! printf '%s' "$limpo" | grep -Eq "${ini}wait[[:space:]]*$"; then
  nega "Trava de processos: \`&\` solto deixa o processo em segundo plano sem dono. Para paralelo curto, termine o comando com \`wait\`; para servidor, use run_in_background no Bash com \`timeout\` (até 60m) na frente."
fi

# (2) Servidor ou watch sem timeout.
fim_tok='([[:space:]]|$|[;&|)])'
servidor="${ini}(npm|pnpm|yarn|bun)([[:space:]]+run)?[[:space:]]+(dev|start|preview|serve|watch)[A-Za-z0-9:_-]*${fim_tok}"
servidor+="|${ini}([^[:space:]]*/)?vite([[:space:]]+(dev|serve|preview))?([[:space:]]+-|[[:space:]]*$|[[:space:]]*[;&|)])"
servidor+="|${ini}(next|nuxt|astro|remix)[[:space:]]+(dev|start)${fim_tok}|${ini}(nodemon|http-server|live-server|webpack-dev-server)${fim_tok}"
servidor+="|${ini}(npx[[:space:]]+)?serve([[:space:]]|$)|-m[[:space:]]+http\.server|${ini}vitest[[:space:]]+(watch|dev)${fim_tok}"
servidor+="|[[:space:]]--watch${fim_tok}|${ini}tsc[^;&|]*[[:space:]]-w${fim_tok}|${ini}tail[[:space:]]+(-[a-zA-Z]*[fF])"
servidor+="|playwright[[:space:]]+(test[^;&|]*--ui|show-report|codegen)|${ini}sleep[[:space:]]+infinity"
if printf '%s' "$limpo" | grep -Eq "$servidor"; then
  dur=$(printf '%s' "$limpo" | tr ';&|()' '     ' | awk '
    { for (i = 1; i <= NF; i++) if ($i == "timeout") {
        for (j = i + 1; j <= NF; j++) {
          if ($j ~ /^(-s|-k|--signal|--kill-after)$/) { j++; continue }
          if ($j ~ /^-/) continue
          print $j; exit
        } } }')
  seg=$(printf '%s' "$dur" | awk '/^[0-9]+(\.[0-9]+)?[smhd]?$/ {
      n = $0 + 0; u = substr($0, length($0)); m = 1
      if (u == "m") m = 60; else if (u == "h") m = 3600; else if (u == "d") m = 86400
      printf "%d", n * m }')
  if [ -z "$seg" ] || [ "$seg" -le 0 ]; then
    nega "Trava de processos: servidor ou watch sem teto de tempo. Ponha \`timeout 60m\` (ou menos) na frente do comando, rode com run_in_background e encerre o processo assim que a conferência acabar."
  fi
  if [ "$seg" -gt "$teto" ]; then
    nega "Trava de processos: o teto para servidor ou watch é 60 minutos (timeout ${dur} passou disso). Use \`timeout 60m\` ou menos."
  fi
fi

# (3) Aviso de memória baixa antes de comando pesado (não nega).
pesado="playwright[[:space:]]+test|test:e2e|${ini}(npm|pnpm|yarn|bun)[[:space:]]+(run[[:space:]]+)?(build|check|test)|vite[[:space:]]+build|${ini}vitest|${ini}tsc${fim_tok}"
if printf '%s' "$limpo" | grep -Eq "$pesado"; then
  livre=$(awk '/^MemAvailable:/ { printf "%d", $2 / 1024 }' /proc/meminfo 2>/dev/null)
  if [ -n "$livre" ] && [ "$livre" -lt 2048 ]; then
    jq -n --arg c "Memória baixa: ${livre} MB disponíveis (aviso abaixo de 2048 MB). Antes deste comando pesado, encerre servidores e processos em segundo plano que esta sessão deixou rodando e já não usa; se a memória continuar baixa, diga ao responsável em uma frase." \
      '{hookSpecificOutput:{hookEventName:"PreToolUse",additionalContext:$c}}'
  fi
fi
exit 0
