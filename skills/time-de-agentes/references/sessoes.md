# Sessões e skills por tipo de fatia (referência da time-de-agentes)

Índice:

- Sessões: teto de contexto, número de sessões, coordenação
- Skills por tipo de fatia

## Sessões

- **Teto de ~300 mil tokens de contexto** (a compactação automática dispara perto de 368 mil e
  cortava o handoff tarde demais). O maior gasto é o contexto da sessão principal (56% na semana
  medida). O hook `auto-handoff.sh` avisa ao passar; termine só o passo em curso, grave o handoff
  (arquivo de estado do projeto) e peça o `/clear`. O arquivo de estado fica curto: ao gravar,
  apague o que já entrou ou já está anotado em outro lugar (spec, ADR, issue, PR) e deixe só o
  ponteiro. Ao fechar uma tarefa (PR/MR aberto), também. Tarefa nova não começa em sessão que
  passou do teto.
- **No máximo 2 sessões de desenvolvimento por projeto, divididas por área** (em geral back e
  UI), **mais 1 de ajustes e processo**. O projeto diz no `CLAUDE.md` (ou em `.claude/rules/`)
  que pasta é de qual sessão. Duas sessões nunca editam o mesmo arquivo ao mesmo tempo; tipos e
  contratos compartilhados são do back.
- **Coordenação por arquivo, não por mensagem:** estado, reservas e dependências no arquivo de
  estado do projeto; mensagem só para pedir que a outra sessão pare ou mude o que faz agora.
  Mudança de regra vai para o `CLAUDE.md`/skill.

## Skills por tipo de fatia

No plano, cada fatia ganha um tipo. Ele define o que o worker carrega (campo "Skills:" do brief).
Prevenir custa menos que corrigir depois da revisão, e carregar pelo brief, não pelo cabeçalho do
agente, evita que fatia de backend pague a leitura de design.

| Tipo da fatia | Skills no campo "Skills:" do brief |
|---|---|
| Tela ou componente | `fundamentos-de-design`: só o arquivo e a seção que a fatia usa (ex.: `cor.md` § status), e o design system do projeto |
| Correção de bug | `diagnosing-bugs`, fases 1 e 2: monte a reprodução antes de corrigir; a reprodução é o teste vermelho. Causa desconhecida: `explorer` antes |
| Módulo novo ou fronteira | `codebase-design` decide a interface no plano (`domain-modeling` só se o projeto tem `CONTEXT.md`); o worker segue a interface do plano |
| Área sensível | o worker não pega; você coda, com pre-mortem em alto risco |
| 2+ fatias | `to-issues` depois da spec aprovada (passo 2 do fluxo) |
| Qualquer tipo | `tdd` e `principios-de-codigo` |
