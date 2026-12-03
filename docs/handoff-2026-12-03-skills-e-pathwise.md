# Handoff 03/12: skills no fluxo e adaptação do PathWise

## Objetivo
Resolver as 15 issues abertas em 03/12. Primeiro as skills (Claude-Skills #2 a #9), depois o PathWise (plataforma_financeiro #158 a #164).

## Já decidido
- Os 10 conflitos de design: `docs/proposta-skills-no-fluxo.md`, seção "Decisões de 03/12". O responsável marcou a opção recomendada em todos.
- Exceção de marca do PathWise: a barra inferior (TabBar e indicador em `apps/web/src/components/pathwise/navigation.tsx`) e a abertura dos menus (`.anim-pop`/`.anim-item`: Menu, Select, Autocomplete, Popover do seletor de mês e a folha de ações) ficam como estão. O fechamento segue a decisão 7. A gaveta (Sheet) e a gaveta lateral do desktop seguem as regras novas (comentário na #161).
- Não há passada separada de `simplify`; os itens dela entram na `principios-de-codigo` (#6).

## Fontes
- Relatório: `docs/proposta-skills-no-fluxo.md`, mais o documento visual https://claude.ai/artifact/Ugb7LiAeDP85LJDvaWGtSq.
- Pesquisa de movimento com os links: `docs/pesquisa-movimento-2026-12-03.md`.
- Regras de 30/11: `docs/pesquisa-design-2026-11-30.md`.
- Reels: `docs/reels-2026-12-03.md`.
- Auditoria do PathWise, com arquivo e linha: está nos corpos das issues #159 a #164.

## Ordem sugerida
1. Claude-Skills #2, #3 e #4 (os arquivos novos da `fundamentos-de-design`). São independentes entre si.
2. #5 (SKILL.md, cor.md, vocabulário), que depende das três anteriores.
3. #6, #7, e #8 por último, porque o adendo de UI aponta para a skill pronta. A #9 é pesquisa e pode ir em paralelo.
4. PathWise: a #158 (PR só de doc) antes do código; depois #159, #160 e #161 (movimento) e #162, #163 e #164 (botões, desabilitado, toque). A #162 e a #163 tocam os mesmos botões que as #143 e #149.

## Atenção
- `~/.claude/skills` não aceita escrita pelo Bash no sandbox; use Edit e Write.
- O PathWise é de UI, sem regra de negócio: um PR por grupo, revisão final pelo `code-reviewer` no Opus. Suíte completa e e2e só com autorização pedida por modal.
- A worktree principal do PathWise (`/home/gomes/dev/plataforma_financeiro`) está na branch `staging`; trabalhar em worktree própria.
