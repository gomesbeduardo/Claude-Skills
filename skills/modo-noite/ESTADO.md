# Estado da construção do modo noite

Atualizado em 18/11/2026, 11h50. Sessão encerrada a pedido do Gomes (uso em 80%).

## Pronto e verificado
- Skill, spec aprovada, orquestrador (`noite.py`), lançador (`noite`, link em `~/.local/bin/noite`), acompanhamento (`noite ver`), hooks da noite e `noite-settings.json`. Suíte com 125 testes verdes.
- Ajuste aprovado nos hooks globais `auto-handoff.sh` e `time-de-agentes.sh` (quietos quando `CLAUDE_NOITE=1`) e linha "Modo noite (18/11)" no CLAUDE.md global.
- `to-issues` agora pode ser chamada pelo modelo.
- Revisão final do `code-reviewer` (Opus) feita uma vez; os 12 achados de nível crítico, alto e médio foram corrigidos, cada um com o seu teste.

## Teste real em `gomesbeduardo/teste-noite` (privado, base `dev`)
Passaram:
- #1: execução, verificação, revisão no Opus e PR #4. Sem merge.
- #2: virou pendência P1. A trava recusou o `noite` com a P1 aberta (C10, nada mudou). Depois da resposta, a retomada (C5) devolveu a tarefa à fila, guardou o `noite.md` antigo em `.noite/` e a #2 ficou `feita`. A revisão no Fable rodou; o PR da #2 não chegou a abrir porque a noite foi parada.
- #3: troca de sessão com handoff (C4) funcionou várias vezes (sessões 3-1 a 3-12).
- Parada por SIGTERM: lock removido, "interrompida (SIGTERM)" no `noite.md`, nenhuma sessão sobrando.

Não verificados:
- C6 (limite de uso real) e a trava da tampa com o notebook fechado.
- A #3 até o fim, com a compactação no padrão.
- As instruções novas da SKILL (carregar `time-de-agentes` e `review-pr` explicitamente) e o formato destacado de `**Resposta:**` ainda não rodaram numa noite real.

## Achados da noite real, já corrigidos
- A revisão (`/pr-reviewer`) seguia as regras de compactação e handoff da tarefa. Agora os hooks são inertes com `NOITE_SESSAO=revisao`.
- `gh issue view N --comments` falha com erro de GraphQL; a SKILL agora usa `--json`.
- Fidelidade ao fluxo: só uma sessão carregou a `time-de-agentes`. A SKILL agora obriga.
- Cada sessão começa com cerca de 54 mil tokens só de instruções, skills e ferramentas.

## Próximo passo
1. Rodar mais uma noite curta no `teste-noite` para ver a #3 terminar com a compactação normal, a #2 abrir o PR e as sessões carregarem as skills.
2. Fechar a tampa por 2 a 3 minutos durante essa noite e conferir o `journalctl`.
3. Depois, `/modo-noite preparar` no PathWise.

Baixos que ficaram como recomendação: lock com PID reaproveitado após reboot; título `###` dentro de uma resposta; commit `wip` com `--no-verify`.
