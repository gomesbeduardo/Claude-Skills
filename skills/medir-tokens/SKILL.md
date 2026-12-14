---
name: medir-tokens
description: Mede o gasto de tokens do time de agentes (sessão principal, workers, revisores, Fable) num período e compara com a linha de base de 13–19/10/2026, de antes dos cortes de economia. Use quando o responsável pedir "medir tokens", "como está o gasto", "a economia funcionou?", ou ao ler o relatório semanal.
---

# medir-tokens

Lê os registros do Claude Code (`~/.claude/projects/*/*.jsonl` e `*/subagents/*.jsonl`) e mede:

- o peso de cada agente (milhões de tokens equivalentes de entrada: leitura de cache 0,1, escrita 1,25, saída 5 — serve para comparar, não é preço);
- o contexto médio da sessão principal e a fração de chamadas acima do teto de 300 mil (a base de outubro foi medida com o teto antigo, de 350 mil, e o relatório diz isso na linha da comparação);
- as metas dos cortes de 19/10 (skill `time-de-agentes`): chamadas do `advisor` (modelo escolhido pelo responsável), `SendMessage`, workers acima de 40 chamadas e workers que leram PRD ou plano.

## Como rodar

```sh
python3 -I ~/.claude/skills/medir-tokens/medir.py                       # últimos 7 dias
python3 -I ~/.claude/skills/medir-tokens/medir.py --desde 2026-10-20 --ate 2026-10-27
python3 -I ~/.claude/skills/medir-tokens/medir.py --projeto dash-excel  # um projeto
```

A linha de base fica em `base.json`, nesta pasta. `--salvar-base` troca a base; só faça isso com o ok do responsável.

## Relatório semanal automático

O timer `claude-medir-tokens.timer` (systemd do usuário) roda o `semanal.sh` toda segunda às 9h07. Se o computador estiver desligado nessa hora, roda no próximo login. O relatório vai para `~/.local/share/claude-notas/medicoes/AAAA-MM-DD.md`, e uma notificação da área de trabalho mostra o resumo.

- Ver o próximo disparo: `systemctl --user list-timers claude-medir-tokens.timer`.
- Desligar: `systemctl --user disable --now claude-medir-tokens.timer`.

## Ao ler o relatório com o responsável

Responda primeiro se cada corte funcionou (meta atingida ou não, com o número contra a base). Depois aponte o maior gasto que sobrou e proponha um ajuste concreto, em uma frase cada. Lembre que o `advisor` (modelo escolhido pelo responsável) não aparece nos registros: o relatório só conta as chamadas (~400 mil tokens cada).

Reinstalar o timer (máquina nova): `cp ~/.claude/skills/medir-tokens/systemd/* ~/.config/systemd/user/ && systemctl --user daemon-reload && systemctl --user enable --now claude-medir-tokens.timer`.
