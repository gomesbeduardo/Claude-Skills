#!/bin/sh
# Stop: linha do tempo do ~/.claude. Ao fim de cada turno, se algum arquivo versionado
# (lista de permissão no ~/.claude/.gitignore) mudou, faz um commit com a data e os arquivos
# tocados; depois, se o main local está à frente do origin (GitHub, gomesbeduardo/Claude-Skills,
# privado), faz o push em segundo plano. Push que falha fica para o próximo turno. Diff com cara
# de segredo não sobe: o motivo vai para ~/.claude/versiona-claude.log. Desfazer: git -C ~/.claude
# log, git -C ~/.claude diff <commit>, git -C ~/.claude restore --source <commit> -- <arquivo>.
repo="$HOME/.claude"
log="$repo/versiona-claude.log"
[ -d "$repo/.git" ] || exit 0
cat >/dev/null
mudou=$(git -C "$repo" status --porcelain 2>/dev/null)
if [ -n "$mudou" ]; then
  arquivos=$(printf '%s\n' "$mudou" | awk '{print $NF}' | head -n 6 | tr '\n' ' ')
  n=$(printf '%s\n' "$mudou" | wc -l | tr -d ' ')
  git -C "$repo" add -A >/dev/null 2>&1 || exit 0
  git -C "$repo" commit -q -m "auto $(date '+%Y-%m-%d %H:%M'): ${n} arquivo(s) — ${arquivos}" >/dev/null 2>&1 || true
fi
git -C "$repo" remote get-url origin >/dev/null 2>&1 || exit 0
[ "$(git -C "$repo" branch --show-current)" = main ] || exit 0
[ "$(git -C "$repo" rev-list --count origin/main..main 2>/dev/null)" != 0 ] || exit 0
# O próprio hook fica fora da varredura: ele traz os padrões como texto.
if git -C "$repo" diff origin/main..main -- . ':!hooks/versiona-claude.sh' | grep '^+' |
  grep -qE 'ghp_[A-Za-z0-9]{20,}|github_pat_|glpat-|sk-ant-|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY'; then
  echo "$(date '+%Y-%m-%d %H:%M') push suspenso: diff com cara de segredo (git -C ~/.claude diff origin/main..main)" >>"$log"
  exit 0
fi
setsid sh -c "timeout 60 git -C '$repo' push -q origin main >>'$log' 2>&1 ||
  echo \"\$(date '+%Y-%m-%d %H:%M') push falhou; tenta de novo no próximo turno\" >>'$log'" \
  </dev/null >/dev/null 2>&1 &
exit 0
