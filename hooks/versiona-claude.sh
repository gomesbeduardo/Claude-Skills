#!/bin/sh
# Stop: linha do tempo do ~/.claude. Ao fim de cada turno, se algum arquivo versionado
# (lista de permissão no ~/.claude/.gitignore) mudou, faz um commit local com a data e os
# arquivos tocados. Nunca faz push: o repo não tem remoto. Desfazer: git -C ~/.claude log,
# git -C ~/.claude diff <commit>, git -C ~/.claude restore --source <commit> -- <arquivo>.
repo="$HOME/.claude"
[ -d "$repo/.git" ] || exit 0
cat >/dev/null
mudou=$(git -C "$repo" status --porcelain 2>/dev/null)
[ -n "$mudou" ] || exit 0
arquivos=$(printf '%s\n' "$mudou" | awk '{print $NF}' | head -n 6 | tr '\n' ' ')
n=$(printf '%s\n' "$mudou" | wc -l | tr -d ' ')
git -C "$repo" add -A >/dev/null 2>&1 || exit 0
git -C "$repo" commit -q -m "auto $(date '+%Y-%m-%d %H:%M'): ${n} arquivo(s) — ${arquivos}" >/dev/null 2>&1 || true
exit 0
