#!/usr/bin/env bash
# UserPromptSubmit: lembra o Claude de perguntar, por modal, se o responsável quer ligar um
# plugin MCP pesado (desligado por padrão) quando o prompt ou o projeto sugere que ele vai ser
# usado. Lista em hooks/dados/mcp-sob-demanda.json (spec 002). Dispara no máximo uma vez por
# sessão e plugin. Nunca bloqueia o prompt.
lista="${MCP_SOB_DEMANDA_LISTA:-$(dirname "$0")/dados/mcp-sob-demanda.json}"
cache="${MCP_SOB_DEMANDA_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/claude-lembrete/mcp-sob-demanda}"
export LC_ALL=C.UTF-8

entrada=$(cat)
jq -e 'type == "array"' "$lista" >/dev/null 2>&1 || exit 0

sessao=$(jq -r '.session_id // empty' <<<"$entrada")
cwd=$(jq -r '.cwd // empty' <<<"$entrada")
[ -n "$sessao" ] || exit 0

# minúsculas e sem acento, para comparar palavra do prompt
normaliza() { tr '[:upper:]' '[:lower:]' | sed 'y/áàâãäéèêëíìîïóòôõöúùûüçÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ/aaaaaeeeeiiiiooooouuuucaaaaaeeeeiiiiooooouuuuc/'; }
prompt_bruto=$(jq -r '.prompt // empty' <<<"$entrada")
# mensagem de subagente ou de outra sessão chega como prompt: não é o responsável falando
case "${prompt_bruto#"${prompt_bruto%%[![:space:]]*}"}" in
  "Another Claude session sent a message:"* | "<agent-message"* | "<cross-session-message"* | \
  "<teammate-message"* | "<task-notification"* | "[SYSTEM NOTIFICATION"*) exit 0 ;;
esac
# só letras e dígitos, palavras separadas por um espaço e cercadas de espaço: casa por palavra inteira
palavras_inteiras() { normaliza | tr -c 'a-z0-9' ' ' | tr -s ' ' | sed 's/^/ /; s/$/ /'; }
prompt=$(palavras_inteiras <<<"$prompt_bruto")

# plugin ligado em alguma settings: o MCP falhou ou está subindo, ligar de novo não ajuda
settings=("${MCP_SOB_DEMANDA_SETTINGS:-$HOME/.claude/settings.json}")
[ -n "$cwd" ] && settings+=("$cwd/.claude/settings.json" "$cwd/.claude/settings.local.json")

# processo claude desta sessão: sobe a partir do PPID até comm == claude
raiz="${MCP_SOB_DEMANDA_CLAUDE_PID:-}"
if [ -z "$raiz" ]; then
  raiz=$PPID
  while [ "$raiz" -gt 1 ] && [ "$(cat "/proc/$raiz/comm" 2>/dev/null)" != "claude" ]; do
    raiz=$(awk '{print $4}' "/proc/$raiz/stat" 2>/dev/null)
  done
  # sem ancestral claude, usa o pai do hook: nunca o PID 1, que tornaria a máquina inteira "descendente"
  [ "${raiz:-0}" -gt 1 ] || raiz=$PPID
fi

# cmdline de todos os descendentes da raiz
descendentes=$(ps -eo pid=,ppid= | awk -v r="$raiz" '
  { pai[$1] = $2 }
  END { for (p in pai) { q = p; while (q > 1) { if (pai[q] == r) { print p; break } q = pai[q] } } }')
cmdlines=""
for pid in $descendentes; do
  cmdlines+=$({ tr '\0' ' ' <"/proc/$pid/cmdline"; } 2>/dev/null)$'\n'
done

marcador="$cache/$(tr -c 'A-Za-z0-9_-' '_' <<<"$sessao")"
avisos=""
disparados=()

while IFS= read -r item; do
  plugin=$(jq -r '.plugin' <<<"$item")
  nome=$(jq -r '.nome' <<<"$item")
  grep -qxF "$plugin" "$marcador" 2>/dev/null && continue

  ligado=0
  for arq in "${settings[@]}"; do
    jq -e --arg p "$plugin" '.enabledPlugins[$p] == true' "$arq" >/dev/null 2>&1 && ligado=1
  done
  [ "$ligado" = 1 ] && continue

  rodando=0
  while IFS= read -r proc; do
    [ -n "$proc" ] && grep -qF -- "$proc" <<<"$cmdlines" && rodando=1
  done < <(jq -r '.processo[]' <<<"$item")
  [ "$rodando" = 1 ] && continue

  casou=0
  while IFS= read -r palavra; do
    palavra=$(palavras_inteiras <<<"$palavra")
    [ "$palavra" != "  " ] && [[ "$prompt" == *"$palavra"* ]] && casou=1
  done < <(jq -r '.palavras[]' <<<"$item")
  while IFS= read -r pasta; do
    pasta="${pasta/#\~/$HOME}"
    [ -n "$pasta" ] && { [ "$cwd" = "$pasta" ] || [[ "$cwd" == "$pasta"/* ]]; } && casou=1
  done < <(jq -r '.projetos[]' <<<"$item")
  [ "$casou" = 1 ] || continue

  disparados+=("$plugin")
  avisos+="
Plugin $nome ($plugin) está desligado nesta sessão. Antes de precisar das ferramentas dele, pergunte por modal (AskUserQuestion): \"Quer usar o $nome nesta sessão?\", com as opções, nesta ordem: \"Sim, ligar o $nome\", \"Não\" e \"Usar o Claude in Chrome\" (já está ligado e não gasta memória extra). Se a resposta for sim, diga ao responsável para digitar \`/plugin enable $plugin\` e depois \`/reload-plugins\` (ou \`/reload-plugins --force\` se o reload for adiado); ligar no meio da sessão invalida o cache do prompt. Se for não ou Chrome, siga sem o $nome."
done < <(jq -c '.[]' "$lista")

[ ${#disparados[@]} -gt 0 ] || exit 0
mkdir -p "$cache" 2>/dev/null
printf '%s\n' "${disparados[@]}" >>"$marcador"
jq -n --arg ctx "$avisos" '{hookSpecificOutput: {hookEventName: "UserPromptSubmit", additionalContext: $ctx}}'
