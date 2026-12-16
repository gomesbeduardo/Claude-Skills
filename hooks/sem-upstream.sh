#!/usr/bin/env bash
# PreToolUse (Bash): nada vai para o repositório original de um fork (pedido do responsável, 08/12).
# Nega, para cada repo da lista `bloqueados`:
#  (1) git push para um remoto cuja URL é desse repo, ou para a URL direta;
#  (2) comando do gh que escreve (cria, comenta, edita, fecha, mergeia, api com POST/PATCH/PUT/DELETE
#      ou com campos) e cita o repo, ou que não diz --repo/-R quando o gh resolveria para ele
#      (o gh prefere o remoto `upstream` quando não há `gh repo set-default`).
# Leitura (gh issue list/view, gh api GET, git fetch) passa.
# Para proteger outro original, acrescente "dono/repo" à lista.
# Em qualquer repo, nega também (0) git push que apaga branch remota por refspec (`git push origin :x`
# ou `+:x`), que a regra de permissão não consegue expressar (16/12; o `--delete` fica na regra deny).
bloqueados=("NexVar/NexNotch")

entrada=$(cat)
cmd=$(printf '%s' "$entrada" | jq -r '.tool_input.command // empty' 2>/dev/null)
[ -n "$cmd" ] || exit 0
cwd=$(printf '%s' "$entrada" | jq -r '.cwd // empty' 2>/dev/null)
[ -d "$cwd" ] || cwd=$PWD
baixo=$(printf '%s' "$cmd" | tr '[:upper:]' '[:lower:]')
case "$baixo" in *git*|*gh*) ;; *) exit 0 ;; esac

nega() {
  jq -n --arg r "Trava do original: $1 O trabalho só muda no seu repositório (origin). Nada vai para o repositório original." \
    '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$r}}'
  exit 0
}

# Remotos do repo atual cujo endereço é de um repo bloqueado.
remotos_bloqueados=()
if git -C "$cwd" rev-parse --git-dir >/dev/null 2>&1; then
  while read -r nome url _; do
    u=$(printf '%s' "$url" | tr '[:upper:]' '[:lower:]')
    for b in "${bloqueados[@]}"; do
      bb=$(printf '%s' "$b" | tr '[:upper:]' '[:lower:]')
      case "$u" in *"$bb"|*"$bb".git|*"$bb"/) remotos_bloqueados+=("$nome") ;; esac
    done
  done < <(git -C "$cwd" remote -v 2>/dev/null | sort -u)
fi

cita_bloqueado() {
  for b in "${bloqueados[@]}"; do
    case "$baixo" in *"$(printf '%s' "$b" | tr '[:upper:]' '[:lower:]')"*) return 0 ;; esac
  done
  return 1
}

ini='(^|[;&|(`/[:space:]])'
gitpush="${ini}git([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+push"

# (0) git push que apaga branch remota por refspec vazio (`:branch` ou `+:branch`), em qualquer repo.
if printf '%s' "$baixo" | grep -Eq "${gitpush}([[:space:]]+[^;&|[:space:]]+)*[[:space:]]+[\"']?\+?:[^[:space:]]"; then
  jq -n --arg r "Trava de branch remota: o git push com refspec que começa por \":\" apaga a branch no remoto. Apagar branch remota é decisão do responsável; peça a ele." \
    '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$r}}'
  exit 0
fi

# (1) git push
if printf '%s' "$baixo" | grep -Eq "${gitpush}([[:space:]]|$)"; then
  cita_bloqueado && nega "o git push aponta para a URL do repositório original."
  for r in "${remotos_bloqueados[@]}"; do
    if printf '%s' "$baixo" | grep -Eq "[[:space:]]push([[:space:]]+-[^[:space:]]+)*[[:space:]]+${r}([[:space:]]|$)"; then
      nega "o remoto \`$r\` é o repositório original."
    fi
  done
  # git push sem remoto: vale o destino de push da branch atual.
  if ! printf '%s' "$baixo" | grep -Eq "[[:space:]]push([[:space:]]+-[^[:space:]]+)*[[:space:]]+[^-[:space:]]"; then
    br=$(git -C "$cwd" symbolic-ref --short -q HEAD 2>/dev/null)
    destino=$(git -C "$cwd" config --get "branch.$br.pushRemote" 2>/dev/null || git -C "$cwd" config --get remote.pushDefault 2>/dev/null || git -C "$cwd" config --get "branch.$br.remote" 2>/dev/null)
    for r in "${remotos_bloqueados[@]}"; do
      [ "$destino" = "$r" ] && nega "a branch atual empurra para \`$r\`, que é o repositório original."
    done
  fi
fi

# (1b) Commit que cita issue ou PR do original: o GitHub cria referência cruzada lá quando sobe.
if printf '%s' "$baixo" | grep -Eq "${ini}git([[:space:]]+-[^[:space:]]+)*[[:space:]]+(commit|tag|notes)([[:space:]]|$)"; then
  for b in "${bloqueados[@]}"; do
    bb=$(printf '%s' "$b" | tr '[:upper:]' '[:lower:]')
    printf '%s' "$baixo" | grep -Fq -e "$bb#" -e "github.com/$bb/issues" -e "github.com/$bb/pull" \
      && nega "a mensagem cita uma issue ou PR do original, e o GitHub criaria uma referência cruzada lá. Descreva sem o link (por exemplo, \"issue 1 do repositório original\")."
  done
fi

# (2) gh que escreve
if printf '%s' "$baixo" | grep -Eq "${ini}gh[[:space:]]"; then
  escreve=1
  if printf '%s' "$baixo" | grep -Eq "${ini}gh[[:space:]]+api([[:space:]]|$)"; then
    printf '%s' "$baixo" | grep -Eq "(-x|--method)[[:space:]=]*(post|patch|put|delete)|[[:space:]](-f|-F|--field|--raw-field|--input)([[:space:]=]|$)" || escreve=0
    printf '%s' "$cmd" | grep -Eq "[[:space:]]-F([[:space:]=]|$)" && escreve=1
  elif ! printf '%s' "$baixo" | grep -Eq "${ini}gh[[:space:]]+[a-z-]+[[:space:]]+(create|comment|edit|close|reopen|merge|review|delete|lock|unlock|transfer|pin|unpin|develop|ready|upload|enable|disable|run|rerun|cancel|set|add|remove|rename|archive|sync)([[:space:]]|$)"; then
    escreve=0
  fi
  if [ "$escreve" = 1 ]; then
    cita_bloqueado && nega "o comando do gh escreve no repositório original."
    if [ "${#remotos_bloqueados[@]}" -gt 0 ] && ! printf '%s' "$baixo" | grep -Eq "[[:space:]](-r|--repo)([[:space:]=])"; then
      base=$(git -C "$cwd" config --get-regexp '^remote\..*\.gh-resolved$' 2>/dev/null | awk '$2=="base"{split($1,p,"."); print p[2]}' | head -1)
      if [ -z "$base" ]; then
        nega "o gh escreveria sem --repo, e sem \`gh repo set-default\` ele prefere o remoto do original. Passe --repo dono/repo do seu repositório ou rode \`gh repo set-default\` com o seu."
      fi
      for r in "${remotos_bloqueados[@]}"; do
        [ "$base" = "$r" ] && nega "o repositório padrão do gh (\`gh repo set-default\`) é o original. Passe --repo do seu repositório."
      done
    fi
  fi
fi
exit 0
