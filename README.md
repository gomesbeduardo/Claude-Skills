# Claude-Skills

Configuração pessoal do Claude Code (`~/.claude`), versionada para desfazer mudanças e manter
uma linha do tempo. Repositório privado.

## O que tem

- `CLAUDE.md`: instruções globais.
- `settings.json`: hooks, plugins e preferências.
- `statusline.sh`: a barra de status.
- `agents/`: os agentes do time (explorer, worker, revisores, spec-writer, advisor-opus…).
- `hooks/`: as travas e lembretes (time de agentes, revisão de PR, guia de UI, versionamento).
- `skills/`: as skills próprias (time-de-agentes, review-pr…).
- `skills-lock.json`: cópia de `~/.agents/.skill-lock.json`, a lista das skills de terceiros
  instaladas por `npx skills`. Em `skills/` elas aparecem só como link.
- `plugins/installed_plugins.json` e `known_marketplaces.json`: quais plugins estão instalados.

Ficam de fora, pela lista de permissão do `.gitignore`: conversas, cache, credenciais,
telemetria e os plugins em si.

## Linha do tempo

O hook `Stop` (`hooks/versiona-claude.sh`) faz um commit ao fim de cada turno em que algo
versionado mudou. O envio ao GitHub é manual: `git -C ~/.claude push`.

```sh
git -C ~/.claude log --stat                       # o que mudou e quando
git -C ~/.claude diff <commit> -- <arquivo>       # comparar com uma versão antiga
git -C ~/.claude restore --source <commit> -- <arquivo>   # voltar um arquivo
git -C ~/.claude revert <commit>                  # desfazer um commit inteiro
```
