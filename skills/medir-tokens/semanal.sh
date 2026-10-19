#!/bin/sh
# Rodado toda segunda pelo timer do systemd do usuário (claude-medir-tokens.timer): mede os 7
# dias anteriores, compara com a linha de base (base.json, semana de 13–19/10/2026, antes dos
# cortes de economia) e grava o relatório em ~/.local/share/claude-notas/medicoes/. Avisa por
# notificação da área de trabalho. Desligar: systemctl --user disable --now claude-medir-tokens.timer
aqui=$(dirname "$0")
dia=$(date +%F)
saida="$HOME/.local/share/claude-notas/medicoes/$dia.md"
mkdir -p "$(dirname "$saida")"
python3 -I "$aqui/medir.py" --saida "$saida" >/dev/null 2>"$saida.erro" || {
  gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications \
    --method org.freedesktop.Notifications.Notify "Claude" 0 "" "Medição de tokens falhou" "Veja $saida.erro" "[]" "{}" 0 >/dev/null 2>&1
  exit 1
}
rm -f "$saida.erro"
resumo=$(grep -E "Contexto médio|acima do teto|advisor|leram PRD" "$saida" | sed 's/^- //' | head -4 | tr '\n' ' ')
gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications \
  --method org.freedesktop.Notifications.Notify "Claude" 0 "" "Medição semanal de tokens" \
  "$resumo — relatório: $saida (no Claude: /medir-tokens)" "[]" "{}" 0 >/dev/null 2>&1
exit 0
