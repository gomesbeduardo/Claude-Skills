# Handoff: design system PathWise e skill fundamentos-de-design (30/11/2026)

## Feito
- Skill `~/.claude/skills/fundamentos-de-design/` (SKILL.md, raio.md, cor.md), commitada pelo hook (último commit bd035bf). O zip para o claude.ai fica em `/tmp/claude-1000/-home-gomes/a6b50185-fd57-4356-ac09-ce8927d613e3/scratchpad/fundamentos-de-design.zip`; o responsável ainda precisa subir em Customize > Skills (o scratchpad pode sumir: refaça o zip com o comando da seção Manutenção da SKILL.md).
- Design system PathWise no Claude Design (https://claude.ai/artifact/L8tE6xFvEDo5yvF4ctroa5), versão 63:
  - token `danger-mark` (claro #c8323b, escuro #e45b61) para barra estourada, linha de teto e borda de erro; `orcamento-estourado` e `limite-critico` apontam para ele; botão e toast seguem em `danger-solid`;
  - raio aninhado: campo e botão dentro de FieldGroup e diálogo com radius-sm (12), item de menu com calc(radius-md − 6px) = 10;
  - README com a subseção Forma e a tabela de pares de contraste (recalculada, sem divergência);
  - README do SummaryCard descreve shadow-card sem borda; READMEs de FieldGroup, Button e ConfirmDialog citam radius-sm aninhado;
  - a cópia `components/src/src/styles/pathwise.css` dentro do sistema também ganhou `--danger-mark`.
- Prancha da proposta: https://claude.ai/artifact/6ersRjXYbfnB9Re1tHsJtu (não atualizada; a nota verde ainda diz "aplicar quando houver código").
- Pesquisa bruta (44 regras novas e 10 skills prontas com licença): `~/.claude/docs/pesquisa-design-2026-11-30.md`.

## Pendente
1. Cópias de código fora do Claude Design, que agora divergem: `~/dev/pathwise-kit-18-11/project/tokens.json` e `.../components/src/src/styles/pathwise.css`, e a skill `~/dev/plataforma_financeiro/.claude/skills/pathwise-design-system/SKILL.md`. O plataforma_financeiro está em main (f0ba49b) com a worktree suja de outra sessão (ESTADO-SESSAO.md, .agents/, .impeccable/). Propagar exige branch, worker e PR.
2. Escolher quais regras da pesquisa entram na skill e em que arquivos (sugestão: `movimento.md` adaptado de emilkowalski/skills, MIT; `interacao.md` com alvo de toque, foco, hover, desabilitado, formulários; `tipografia-e-espaco.md`; `sombra.md`). Registrar cada origem em `skills/SOURCES.md`. Refazer o zip e lembrar do upload.
3. Atualizar a nota verde da prancha para "aplicado na versão 63".

## Decisões do responsável (30/11, por modal)
- Cópias de código: propagar em branch nova e PR no plataforma_financeiro (e no kit), pelo worker, com critérios de aceite antes e uma revisão final. Não tocar a worktree suja da outra sessão: usar worktree separada.
- Skill: os quatro grupos (interação e formulários, movimento, tipografia e espaço, sombra e layout) entram em análise, mas antes o responsável quer **pranchas no Claude Design mostrando cada grupo aplicado** (antes e depois, com o PathWise como exemplo), porque ainda não sabe se quer todos nem se estão certos. Nada entra na skill antes de ele ver as pranchas e aprovar.
- Ordem sugerida para a próxima sessão: pranchas primeiro (não depende de código), depois a propagação em PR.

## Pranchas das regras (feitas em 30/11, versão 11 da prancha)
Pranchas 5 a 8 (interação e formulários, movimento, tipografia e espaço, sombra e layout) publicadas abaixo das antigas, com antes e depois, força da evidência e o selo "PathWise hoje". Ninguém viu renderizado ainda: alturas, sobreposição e as demos de hover e clique estão sem conferência. Achados do "PathWise hoje" que viram candidatos a correção no design system: ease-exit é ease-in (regra 31); `.gs-pick::before` e `.goal` animam de scale(0) (32); peso muda na aba e no segmentado selecionados (11); sem text-wrap (9); sem scrollbar-gutter (36); alfa das sombras sobe com a elevação (19); line-height e tamanhos em px (6, 12). Esperando o responsável marcar quais regras quer.

**30/11: o responsável aprovou todas as 44 regras** para a skill (os quatro grupos). Pediu mais uma pesquisa sobre PWA e apps mobile: uma geral para todos os projetos e uma focada no PathWise. Resultado em `~/.claude/docs/pesquisa-pwa-mobile-2026-11-30.md`.

**Decisões de 30/11 sobre a pesquisa PWA:**
- As 43 regras gerais de PWA e mobile passam pelo mesmo caminho: pranchas de antes e depois no PathWise (prancha 9 em diante, mesmo artefato), aprovação do responsável, depois um arquivo `pwa-mobile.md` na skill. Regras de memória ou sem fonte ficam marcadas.
- Lacunas do PathWise viraram issues no plataforma_financeiro: #149 (Enviar atrás do teclado), #150 (push com valor no design system), #151 (ocultar valores), #152 (voltar do Android), #153 (manifest), #154 (lançamento rápido), #155 (menos no teclado do iOS); comentários em #25 (persist e desfazer offline) e #26 (estado do service worker). P3 ficou só no doc de pesquisa.

## Próxima sessão, em ordem
1. Pôr as 44 regras aprovadas na skill (quatro arquivos novos, SOURCES.md, zip e lembrete de upload).
2. Pranchas das 43 regras de PWA e mobile.
3. PR no plataforma_financeiro propagando danger-mark e raio aninhado (worktree separada).
