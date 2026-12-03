# Proposta: skills ao longo do fluxo de desenvolvimento

Data: 03/12/2026. Estado: proposta, nada aplicado nas skills.

## Pedido

Ver que skills de revisão e qualidade podem entrar na `pr-reviewer` conforme o PR e o projeto, e
depois estender a ideia ao fluxo inteiro (spec, worker, conferência visual, revisão). Rever todas
as skills instaladas, ampliar a `fundamentos-de-design` com o material espalhado e medir num eval
se a `simplify` vale uma passada antes da revisão final.

## Ideia central

Uma skill entra como critério no momento em que a decisão é tomada. Critério no brief do worker
evita o achado; o mesmo critério na revisão final só o detecta depois, e custa uma rodada de
correção. Por isso o peso maior vai para a spec e o worker, e a revisão final ganha só o adendo
que confere o mesmo critério.

Três limites do fluxo continuam valendo:

- No máximo duas revisões por entrega. Skill que abre outro agente revisor fica fora.
- Só o `worker` escreve código. Skill que edita código entra pelo worker ou fica fora.
- Nada que baixe regra da rede a cada execução, nem que instale pacote.

## Mapa por tipo de fatia

A sessão principal marca o tipo de cada fatia no plano. O tipo decide o campo novo "Skills" do
brief do worker e o adendo do brief da `pr-reviewer`. Uma tabela só, na `time-de-agentes`.

| Tipo da fatia | Spec e plano (Opus) | Worker (campo "Skills" do brief) | Conferência visual (Opus) | Revisão final (`pr-reviewer`) |
|---|---|---|---|---|
| Tela ou componente | `fundamentos-de-design` vira critério testável na spec (contraste AA, estados, toque 44 px, movimento) | ler só o arquivo da skill que a fatia usa (ex.: `cor.md` § status) | checklist da `fundamentos-de-design`; `impeccable` só em `audit` ou `critique`, sem editar | adendo de UI: lista do que se confere lendo o código, com gravidade fixa |
| Correção de bug | causa desconhecida: `explorer` antes | fases 1 e 2 da `diagnosing-bugs`: reproduz primeiro, e a reprodução é o teste vermelho | | |
| Módulo novo ou fronteira | `codebase-design` e `domain-modeling` (só se o projeto tem `CONTEXT.md`) decidem a interface no plano | segue a interface do plano | | |
| Entrega com 2+ fatias ou fila da noite | `to-issues` depois da spec aprovada | | | |
| Área sensível (Opus coda com o ok) | | | | linha "security-review recomendado, porque o diff toca X" |
| Qualquer tipo | `grilling` por modal, `write-spec` | `tdd`, `principios-de-codigo` (como hoje) | | lista de cheiros de código (Fowler) da `code-review` na rubrica, eixo Padrões |

Dois pontos de atrito precisam de uma linha no brief do worker, porque ele não fala com você:

- A `tdd` manda confirmar as fronteiras de teste com o usuário. No worker, a fronteira vem do
  plano; se faltar, ele devolve `NEEDS_CONTEXT`.
- A `diagnosing-bugs` manda o usuário ordenar as hipóteses (fase 3). O worker para na fase 2 e
  devolve a reprodução; a ordem das hipóteses é da sessão principal.

### Adendo de UI na revisão final

Gravidade fixa, para não virar gosto pessoal:

- **Médio:** contraste abaixo de AA (texto, ícone, placeholder), foco invisível ou
  `outline: none` sem substituto, controle sem rótulo, estado só por cor, alvo de toque abaixo
  de 24 px (44 px em ação principal no celular), animação sem ramo de `prefers-reduced-motion`.
- **Baixo, ou médio quando o projeto tem a regra escrita:** cor ou tamanho literal onde há token,
  `transition: all`, número sem `tabular-nums` em coluna, peso de fonte mudando no hover.
- **Fora:** gosto estético sem regra do projeto ou da skill.

O que depende de tela renderizada (agrupamento, ritmo, alinhamento óptico, sombra, zoom de 200 %)
fica na sua conferência visual, não na revisão de código.

## Mudanças por arquivo

| Arquivo | Mudança |
|---|---|
| `skills/time-de-agentes/SKILL.md` | tabela por tipo de fatia; campo "Skills" no brief do worker; checklist da `fundamentos-de-design` em "Revisão visual é sua"; `to-issues` no passo depois da spec |
| `agents/worker.md` | uma linha: ler as skills do campo "Skills", só a seção indicada; nos atritos de `tdd` e `diagnosing-bugs`, devolver `NEEDS_CONTEXT` |
| `skills/pr-reviewer/SKILL.md` | passo 3: o tipo da fatia escolhe o adendo |
| `skills/pr-reviewer/rubrica.md` | adendo de UI; cheiros de código no eixo Padrões; linha de security-review no relatório |
| `skills/pr-reviewer/evals.md` | caso de tela com contraste ruim; caso sem tela que não pode carregar o adendo |
| `skills/fundamentos-de-design/*` | § abaixo |

Medição: uma semana depois, `medir-tokens` compara o gasto dos workers de tela com o de antes.

## `fundamentos-de-design`

**Hoje:** só raio e cor (`SKILL.md`, `cor.md`, `raio.md`, 26 KB). A descrição diz "raio e cor",
então a skill nem carrega quando o assunto é tipografia ou movimento.

**Pendente desde 30/11:** as 44 regras de `docs/pesquisa-design-2026-11-30.md` (espaço,
tipografia, alinhamento óptico, sombra, estados, movimento, layout, formulários) foram aprovadas
por você e ainda não entraram. O handoff do mesmo dia (`docs/handoff-design-2026-11-30.md`) já
previa os arquivos. As 43 regras de PWA e celular (`docs/pesquisa-pwa-mobile-2026-11-30.md`)
ainda esperam as pranchas e a sua aprovação.

**Regras novas achadas em outras fontes** (referências do plugin `impeccable`, `frontend-design`,
design system do PathWise), fora das 44:

| Tema | Regra | Fonte |
|---|---|---|
| Tipografia | corpo com piso de 16 px; escala por papel (título, corpo, rótulo, metadado), mesmo papel igual em toda tela | `impeccable` `typeset.md` |
| Tipografia | espaço entre parágrafos ou recuo na primeira linha, nunca os dois | `typeset.md` (Butterick) |
| Tipografia | carregar só os pesos usados, fallback com métrica parecida, sem texto invisível | `typeset.md` (web.dev) |
| Espaço | base 4 (dá degraus intermediários); `gap` entre irmãos; mais espaço acima do título que abaixo | `layout.md` |
| Layout | ordem do DOM e do foco igual à ordem visual | `layout.md` (WCAG 1.3.2, 2.4.3) |
| Toque | 44 × 44 no celular e no tablet; nada que dependa de hover | `adapt.md` (WCAG 2.5.5) |
| Movimento | duração: 100–150 ms resposta, 150–300 rotina, 300–500 overlay ou troca de vista; saída mais rápida que a entrada | `animate.md` |
| Movimento | movimento reduzido mantém a resposta de estado (opacidade, cor); zerar tudo com 0,01 ms é defeito | `animate.md` (WCAG 2.3.3) |
| Estados | todo controle tem hover, foco, desabilitado, carregando, erro e vazio | `craft-floor.md` |
| Contraste | placeholder também precisa de 4,5:1 | `craft-floor.md` (WCAG 1.4.3) |
| Superfície colorida | texto secundário tingido da cor da superfície, nunca cinza | `craft-floor.md` |
| Ícones | uma biblioteca, um traço, cor herdada do texto; emoji não é ícone | `craft-floor.md`, PathWise |
| Escrita de interface | botão diz a ação com verbo; erro diz o problema e a saída; offline não é erro | `craft-floor.md`, PathWise |
| i18n | folga de 30–40 % para tradução; propriedades lógicas (`margin-inline`); testar zoom de 200 % | `harden.md` |
| Gráficos | não escrever: apontar para a skill `dataviz` | |

**Conflitos para você decidir** (cada um vira pergunta na hora de aplicar):

1. **O que animar.** A pesquisa (regra 33) diz só `transform` e `opacity`; o `impeccable` libera
   blur, `clip-path` e sombra em região isolada.
2. **Quanto animar.** O PathWise diz "tudo é animado"; a pesquisa diz não animar ação frequente.
3. **Alvo de toque.** A pesquisa (regra 24) diz 24 px mínimo e 44 em ação principal; o
   `impeccable` e o PathWise dizem 44 em tudo no celular.
4. **Medida do texto.** 45–75 caracteres (pesquisa) ou 65–75 (`impeccable`).
5. **Um acento por vista e fundo quase preto tingido.** A `cor.md` recomenda; o `frontend-design`
   chama de cara de IA. Proposta: a skill diz que o design system e o brief vencem, e o revisor
   não marca isso como defeito.
6. **Controle desabilitado.** A pesquisa (regra 27) prefere `aria-disabled` com explicação; o
   PathWise usa opacidade 0,6 sem explicação.

**Estrutura proposta:** os quatro arquivos do handoff (`tipografia-e-espaco.md`, `sombra.md` com
layout, `interacao.md` com formulários, estados e escrita de interface, `movimento.md`), depois
`pwa-mobile.md` quando as pranchas forem aprovadas. O `SKILL.md` ganha as linhas "Arquivos", o
checklist e a descrição nova. Regra só do PathWise (formato de real, campo de data) fica na skill
do projeto.

**Reels do Instagram:** a ler quando você fizer login no Browser 2; o que for de design entra
nesta tabela com a fonte.

## Inventário: o que fica fora do fluxo

| Skill | Motivo |
|---|---|
| `code-review` | abre dois revisores Opus: seria a terceira revisão. Aproveita-se só a lista de cheiros. |
| `web-design-guidelines` | baixa as regras da rede a cada execução; o texto baixado muda sem aviso. |
| `impeccable` `polish`, `live`, agente `finish-reviewer` | editam código ou são um revisor a mais. |
| `frontend-design` | serve a tela nova sem design system; num projeto com design system, briga com ele. |
| `design-an-interface` | marcada como obsoleta; abre três agentes em paralelo. |
| `research` | o agente `researcher` já faz. |
| `claude-handoff` | o fluxo usa o arquivo de estado e `/clear`. |
| `setup-pre-commit`, `git-guardrails-claude-code` | instalam pacote ou mexem em hook; só com pedido seu. |
| `higgsfield-*`, `graphify`, `medir-tokens`, `modo-noite` | fora do ciclo de uma entrega (ferramenta, mídia ou meta). |
| Não instaladas em `~/.agents/skills`: `grill-me`, `handoff`, `ubiquitous-language`, conjunto `caveman` | duplicam skills instaladas ou brigam com o português e a `stop-slop`. |

## Eval: `simplify` contra `principios-de-codigo`

(preenchido abaixo)
