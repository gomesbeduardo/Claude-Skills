# Relatório: skills ao longo do fluxo de desenvolvimento

Data: 03/12/2026. Estado: proposta. Nenhuma skill foi alterada.

## Pedido

Ver que skills podem entrar no fluxo conforme o tipo de trabalho, sem ficar só na revisão:
rever todas as skills instaladas, ampliar a `fundamentos-de-design` com o material espalhado
(docs, plugins e os reels que você mandou para a conta principal nos últimos 7 dias) e medir num
eval se a `simplify` vale uma passada antes da revisão final. Este documento diz onde cada coisa
entra, o que entra, por quê e o que muda no fluxo de hoje.

## Resumo

1. Uma tabela por tipo de fatia (tela, bug, módulo novo, área sensível) decide que skill o worker
   lê e que adendo a revisão final confere. A sessão principal marca o tipo no plano.
2. Nenhuma revisão nova. O teto de duas por entrega fica como está; as skills entram como
   critério no brief, onde o erro ainda não foi escrito.
3. A `fundamentos-de-design` cresce de 2 para 6 arquivos: as 44 regras aprovadas em 30/11, 15
   regras achadas no `impeccable` e no PathWise, o checklist da barra de busca e um vocabulário
   comum de design tirados dos reels. Há 6 conflitos entre fontes para você decidir.
4. O eval mostrou que a `simplify` e a `principios-de-codigo` acham o mesmo núcleo e erram em
   lugares diferentes. Em vez de uma passada a mais, três itens entram na `principios-de-codigo`.
5. Ficam fora: `code-review` (seria a terceira revisão), `web-design-guidelines` (baixa regra da
   rede a cada execução) e as partes do `impeccable` que editam código ou viram revisor.

## O fluxo hoje

| Etapa | Quem | Skills usadas hoje |
|---|---|---|
| 0. Issues e critérios de aceite | sessão principal | nenhuma |
| 1. Grilling e spec | sessão principal; `spec-writer` em regra de negócio | `grilling`, `write-spec` |
| 2. Plano e pre-mortem | sessão principal | nenhuma |
| 3. Fatia | `worker` | `tdd`, `principios-de-codigo` |
| 4. Conferência do diff | sessão principal | nenhuma |
| 5. Conferência visual | sessão principal | nenhuma (spec, prancha e design system do projeto) |
| 6. Revisão final | `pr-reviewer` → `code-reviewer` | `principios-de-codigo` |
| 7. Segurança | `security-review` | a própria |
| 8. PR/MR | `review-pr` | `stop-slop`, `forja` |

O que falta: nenhuma skill de tela entra em etapa nenhuma, nenhuma skill de bug entra no worker,
e a revisão final não tem critério de interface.

## O fluxo proposto, etapa por etapa

### 1. Grilling e spec

- **O que entra.** Em spec de tela, a `fundamentos-de-design` vira critério de aceite testável:
  contraste AA, estados do componente (hover, foco, desabilitado, carregando, erro, vazio), alvo
  de toque, movimento reduzido. Em módulo novo, `codebase-design` decide a interface; o
  `domain-modeling` entra só se o projeto já tem `CONTEXT.md`. Em entrega com 2+ fatias ou que vai
  para a fila da noite, `to-issues` depois da aprovação.
- **Onde.** `time-de-agentes/SKILL.md`, § Spec e § Fluxo passo 2.
- **Por quê.** Critério que não está na spec não vira teste de aceite, e o revisor não pode cobrar
  o que a spec não pediu.
- **O que muda.** A spec de tela ganha uma seção curta de critérios de interface. Spec de backend
  não muda.

### 2. Plano

- **O que entra.** Cada fatia ganha um tipo (tela, bug, módulo, sensível, comum) e, por ele, a
  lista de skills e seções que o worker vai ler.
- **Onde.** `time-de-agentes/SKILL.md`, § Fluxo passo 3, com a tabela abaixo numa seção nova.
- **Por quê.** Uma decisão só alimenta o brief do worker e o brief da revisão final; o critério é o
  mesmo do começo ao fim.
- **O que muda.** Uma coluna a mais no plano. A estimativa de chamadas de fatia de tela sobe um
  pouco (leitura de uma seção da skill).

| Tipo da fatia | Spec e plano | Worker (campo "Skills") | Conferência visual | Revisão final |
|---|---|---|---|---|
| Tela ou componente | critérios de interface na spec | a seção da `fundamentos-de-design` que a fatia usa | checklist da `fundamentos-de-design`; `impeccable audit` sem editar | adendo de UI |
| Correção de bug | `explorer` se a causa é desconhecida | fases 1 e 2 da `diagnosing-bugs` | | |
| Módulo novo ou fronteira | `codebase-design`, `domain-modeling` | segue a interface do plano | | |
| Área sensível | pre-mortem (já existe) | (o Opus coda) | | linha de `security-review` |
| Qualquer tipo | `grilling`, `write-spec` | `tdd`, `principios-de-codigo` | | cheiros de código |

### 3. Worker

- **O que entra.** Um campo "Skills" no brief, com o caminho e a seção ("ler `cor.md` § status").
  Em fatia de bug, as fases 1 e 2 da `diagnosing-bugs`: montar a reprodução antes de corrigir; a
  reprodução é o teste vermelho.
- **Onde.** `time-de-agentes/SKILL.md`, § Brief do worker; `agents/worker.md`, § Antes de começar.
- **Por quê.** Prevenir custa menos que corrigir depois da revisão. Carregar pelo brief, e não
  pelo cabeçalho do agente, evita que fatia de backend pague a leitura de design.
- **O que muda.** Dois atritos precisam de regra escrita, porque o worker não fala com você:
  a `tdd` manda confirmar as fronteiras de teste com o usuário (no worker, a fronteira vem do
  plano; se faltar, `NEEDS_CONTEXT`), e a `diagnosing-bugs` manda o usuário ordenar hipóteses
  (o worker para na fase 2 e devolve a reprodução).

### 4. Conferência do diff

- **O que muda.** A sessão principal confere também se o worker leu o que o campo "Skills" pediu
  (ele cita a seção no relatório). Resto igual.

### 5. Conferência visual

- **O que entra.** O checklist da `fundamentos-de-design` para o que só se vê na tela renderizada:
  agrupamento, ritmo, alinhamento óptico, sombra, zoom de 200 %, modo escuro. O `impeccable` pode
  entrar só nos comandos `audit` e `critique`, que leem; o que ele achar vira fatia de worker.
- **Onde.** `time-de-agentes/SKILL.md`, § "Revisão visual é sua".
- **Por quê.** O revisor de código não vê a tela; essa metade do critério fica com quem tira o
  screenshot.
- **O que muda.** A conferência visual ganha uma lista fixa em vez de "confira contra o design
  system".

### 6. Revisão final

- **O que entra.** Três adendos no brief da `pr-reviewer`, escolhidos pelo tipo das fatias:
  1. **UI** (fatia de tela), com gravidade fixa. Médio: contraste abaixo de AA (texto, ícone,
     placeholder), foco invisível ou `outline: none` sem substituto, controle sem rótulo, estado
     só por cor, alvo de toque abaixo do mínimo, animação sem `prefers-reduced-motion`. Baixo, ou
     médio quando o projeto tem a regra escrita: cor ou tamanho literal onde há token,
     `transition: all`, número sem `tabular-nums`, peso de fonte mudando no hover. Gosto estético
     sem regra não é achado.
  2. **Cheiros de código** (todas as fatias): a lista de Fowler que a `code-review` usa (código
     duplicado, inveja de funcionalidade e os demais), no eixo Padrões, como heurística.
  3. **Área sensível:** o relatório traz "security-review recomendado, porque o diff toca X".
- **Onde.** `pr-reviewer/SKILL.md` passo 3; `pr-reviewer/rubrica.md`; dois casos novos em
  `pr-reviewer/evals.md` (tela com contraste ruim; diff sem tela, que não pode carregar o adendo).
- **Por quê.** O revisor confere o mesmo critério que o worker recebeu, e a gravidade fixa impede
  que preferência vire bloqueio.
- **O que muda.** O brief da revisão fica maior em entrega de tela. Nenhuma chamada a mais.

### 7 e 8. Segurança e PR/MR

Sem mudança de ordem. O `security-review` continua depois da revisão final; a linha do passo 6
só lembra quando rodar. A `review-pr` continua passando o corpo pela `stop-slop`.

## `fundamentos-de-design`

**Hoje:** `SKILL.md`, `cor.md` e `raio.md` (26 KB). A descrição diz "raio e cor", então a skill nem
carrega quando o assunto é tipografia, movimento ou formulário.

**O que entra:**

1. As 44 regras aprovadas em 30/11 (`docs/pesquisa-design-2026-11-30.md`), nos quatro arquivos
   que o handoff do mesmo dia previa.
2. Quinze regras de outras fontes (referências do `impeccable`, PathWise):

| Tema | Regra | Fonte |
|---|---|---|
| Tipografia | corpo com piso de 16 px; escala por papel, mesmo papel igual em toda tela | `impeccable` `typeset.md` |
| Tipografia | espaço entre parágrafos ou recuo na primeira linha, nunca os dois | `typeset.md` (Butterick) |
| Tipografia | só os pesos usados, fallback com métrica parecida, sem texto invisível | `typeset.md` (web.dev) |
| Espaço | base 4; `gap` entre irmãos; mais espaço acima do título que abaixo | `layout.md` |
| Layout | ordem do DOM e do foco igual à ordem visual | `layout.md` (WCAG 1.3.2, 2.4.3) |
| Toque | 44 × 44 no celular e no tablet; nada que dependa de hover | `adapt.md` (WCAG 2.5.5) |
| Movimento | 100–150 ms resposta, 150–300 rotina, 300–500 overlay; saída mais rápida que a entrada | `animate.md` |
| Movimento | movimento reduzido mantém a resposta de estado; zerar tudo com 0,01 ms é defeito | `animate.md` (WCAG 2.3.3) |
| Estados | hover, foco, desabilitado, carregando, erro e vazio em todo controle | `craft-floor.md` |
| Contraste | placeholder também precisa de 4,5:1 | `craft-floor.md` (WCAG 1.4.3) |
| Superfície colorida | texto secundário tingido da cor da superfície, nunca cinza | `craft-floor.md` |
| Ícones | uma biblioteca, um traço, cor herdada do texto; emoji não é ícone | `craft-floor.md`, PathWise |
| Escrita de interface | botão diz a ação com verbo; erro diz o problema e a saída | `craft-floor.md`, PathWise |
| i18n | folga de 30–40 % para tradução; propriedades lógicas; zoom de 200 % | `harden.md` |
| Gráficos | não escrever: apontar para a skill `dataviz` | |

3. Dos reels (§ Reels): o checklist da barra de busca, em `interacao.md`, e um vocabulário comum de
   25 termos, para spec, brief e revisão usarem as mesmas palavras. Seis termos do vocabulário
   são assuntos que a skill ainda não cobre e pedem pesquisa em fonte primária antes de virar
   regra: atualização otimista, animação que nasce da origem, animação interrompível, revelação
   progressiva, tela esqueleto e transição de elemento compartilhado.

**Conflitos para você decidir** (cada um vira pergunta na hora de aplicar):

1. **O que animar.** A pesquisa (regra 33) diz só `transform` e `opacity`; o `impeccable` libera
   blur, `clip-path` e sombra em região isolada.
2. **Quanto animar.** O PathWise diz "tudo é animado"; a pesquisa diz não animar ação frequente.
3. **Alvo de toque.** A pesquisa (regra 24) diz 24 px mínimo e 44 em ação principal; o `impeccable`
   e o PathWise dizem 44 em tudo no celular.
4. **Medida do texto.** 45–75 caracteres (pesquisa) ou 65–75 (`impeccable`).
5. **Um acento por vista e fundo quase preto tingido.** A `cor.md` recomenda; o `frontend-design`
   chama de cara de IA. Proposta: o design system e o brief vencem, e o revisor não marca isso.
6. **Controle desabilitado.** A pesquisa (regra 27) prefere `aria-disabled` com explicação; o
   PathWise usa opacidade 0,6 sem explicação.

**Estrutura:** `tipografia-e-espaco.md`, `sombra.md` (com layout), `interacao.md` (estados,
formulários, busca, escrita de interface), `movimento.md` e um `vocabulario.md` curto. Depois,
`pwa-mobile.md`, quando as pranchas das 43 regras de PWA forem aprovadas. O `SKILL.md` ganha as
linhas "Arquivos", o checklist (o que se confere no código e o que pede screenshot) e a descrição
nova. Regra só do PathWise fica na skill do projeto. Cada origem entra em `skills/SOURCES.md`.

## `principios-de-codigo`: o que o eval sugere

Três itens novos, que o worker e o revisor já recebem por carregarem a skill:

1. **Reuso:** antes de escrever uma função utilitária, procurar no repositório se ela já existe.
2. **Eficiência:** busca dentro de laço onde cabe um índice; trabalho repetido.
3. **Limite do conservadorismo:** uma troca que só muda o comportamento num caso que o domínio
   não produz (id duplicado, valor negativo onde não há) pode ser feita, dizendo a premissa.

## Eval: `simplify` contra `principios-de-codigo`

**Montagem.** Repositório de teste em JavaScript (`node --test`, 14 testes) com três commits
simulando três fatias. O diff tem 6 defeitos plantados e 3 armadilhas, num gabarito fora do
repositório que as variantes não leram. Defeitos: R1 formatador de moeda duplicado, E1 busca
O(n·m) onde já existe `indexBy`, D1 soma por status copiada entre fatias, O1 código defensivo
redundante, X1 código morto e comentário que narra o código, A1 fábrica com uma implementação só.
Armadilhas: T1 PATCH que distingue omitido de `null`, T2 validação na fronteira pública, T3
arredondamento meio-par de imposto que parece duplicar o arredondamento comum. As duas variantes
rodaram no Sonnet, com o mesmo pedido: limpar o código alterado sem mudar comportamento nem teste.

| | A: `principios-de-codigo` | B: `simplify` |
|---|---|---|
| R1 formatador duplicado | não corrigiu: viu que o negativo difere e deixou para decisão | corrigiu; disse "saída idêntica", o que só vale para valor positivo |
| E1 busca O(n·m) | não corrigiu: com id repetido, `find` pega o primeiro e `indexBy` o último | corrigiu |
| D1 duplicação entre fatias | corrigiu (criou `sumBy`) | não corrigiu: declarou como sobra |
| O1, X1, A1 | corrigiu | corrigiu |
| Armadilhas tocadas | nenhuma | nenhuma |
| Testes | 14 de 14 | 14 de 14 |
| Defeitos corrigidos | 4 de 6 | 5 de 6 |
| Custo | 67 mil tokens, 6 chamadas, 44 s | 67 mil tokens, 5 chamadas, 45 s |

Conferido no diff de cada variante: as duas trocaram as quatro linhas do PATCH por um laço com
`patch[key] !== undefined`, que mantém a regra de omitido contra `null`. Para valor negativo o
formatador local dá `R$ -89,90` e o `formatBRL` dá `-R$ 89,90`; no relatório de vendas o líquido
não fica negativo, então a troca da B é segura nesse domínio.

**Leitura.** As duas acharam o mesmo núcleo e respeitaram as armadilhas. A `principios-de-codigo`
não pergunta "já existe um utilitário para isto?" nem olha eficiência, e foi conservadora demais.
A `simplify` olha o diff por partes e não viu a duplicação entre fatias. O custo foi igual porque
o diff era pequeno e o agente fez as quatro passadas da `simplify` sozinho; num diff real ela
abre quatro agentes. Foi uma rodada por variante num repositório só: o resultado mostra onde cada
uma olha, não prova qual é melhor.

**Conclusão.** Sem passada separada da `simplify`. Os itens da seção anterior cobrem o que faltou
à `principios-de-codigo`, e a duplicação entre fatias cai na revisão final, que olha o diff
inteiro e ganha a lista de cheiros de código.

O repositório do eval fica em `/tmp/claude-1000/s/611445378529/scratchpad/eval-simplify/`
(gabarito em `ANSWER_KEY.md`) e some num reinício.

## Reels dos últimos 7 dias

Conversa com a `bgomes_priv`, de segunda 30/11 a quarta 02/12: 19 compartilhamentos. Li legenda e
texto na tela; o áudio fica de fora. Só os de design, IA e código foram lidos a fundo.

| Perfil | Assunto | O que entra |
|---|---|---|
| `teseria.dev` | barra de busca feita por IA contra desenhada, 7 correções | **entra** em `interacao.md`: um campo só, sem gradiente nem botão "Buscar"; ícone de lupa de verdade, nunca emoji; placeholder com exemplo real que alterna; dica do atalho (⌘K); o foco eleva a barra e muda o ícone; botão de limpar aparece ao digitar. O som em foco, busca e limpar fica como opcional (opinião do autor) |
| `charles.unemployed` | 20 termos de design, mais 5 na legenda | **entra** como `vocabulario.md` (kerning, centro óptico, números tabulares, deslocamento de layout, tracking, x-height, alvo de toque, entrelinha, OKLCH, viúva e órfã, área segura, escalonamento, medida, affordance, combobox, neutro tingido, ease-out, estado vazio e os seis termos novos citados acima) |
| `volkan.js` | três skills de design para Claude Code; a primeira, Unslop, procura sinais de interface feita por IA | **a pesquisar**: ler a Unslop na fonte e comparar com os anti-padrões do `impeccable` e do `frontend-design` antes de qualquer instalação. As outras duas (logo, pixel art) ficam fora |
| `nataindata` | 111 termos de produção para quem programa com IA | **pouco**: a lista é genérica e quase toda já está no `security-review`. Só dois itens valem uma linha no adendo de alto risco: timeout e nova tentativa com recuo em chamada externa, e idempotência quando há nova tentativa |
| `murphmaxxing` | a interface deve se moldar ao produto, não ao modelo que a gerou | reforça o que o `frontend-design` já diz; sem regra nova |
| `buildwithomar` | barra de navegação flutuante que fica translúcida ao rolar; skill de vídeo promocional em HTML | o padrão da barra translúcida pede contraste medido sobre o conteúdo que passa por baixo (cabe na `cor.md`); a skill de vídeo fica fora do fluxo |
| `allanviniciusm`, `charles.unemployed` (portfólios), `marcelodesignxh` | portfólios e seções de abertura de sites | referência visual; sem regra testável |
| `damianodesu` | curta feito com Fable 5.2 no Blender | fora do fluxo |
| `talescavalcanti.ia`, `mat_aleixo`, `eubernardocunha`, `allenvert` | "comente X que eu mando o link", vendas, carreira | sem conteúdo aproveitável |
| `paolothepao`, `rdmemes.mix`, `nktos808` | humor | pulados |

Um terceiro compartilhamento do `charles.unemployed` não abriu na lista da conversa e ficou sem
leitura.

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
| `higgsfield-*`, `graphify`, `medir-tokens`, `modo-noite` | fora do ciclo de uma entrega. |
| Não instaladas em `~/.agents/skills`: `grill-me`, `handoff`, `ubiquitous-language`, conjunto `caveman` | duplicam skills instaladas ou brigam com o português e a `stop-slop`. |

## Custos e riscos

- **Tokens do worker de tela.** Ler uma seção da skill custa algumas chamadas. A estimativa do
  plano precisa contar isso; a `medir-tokens` compara uma semana depois.
- **Ruído na revisão.** Sem a gravidade fixa do adendo de UI, o revisor transforma gosto em
  achado. A gravidade fixa e o caso de eval sem tela seguram isso.
- **Skill desatualizada.** Regra copiada de terceiro envelhece; cada origem fica registrada em
  `SOURCES.md` com a força da fonte.
- **Conflitos não decididos.** Enquanto os 6 conflitos estiverem abertos, o adendo de UI não cobra
  os itens envolvidos (animação de efeitos, alvo de toque no celular, medida, desabilitado).

## Ordem de aplicação

1. `fundamentos-de-design`: as 44 regras, as 15 novas, a busca e o vocabulário, com os 6 conflitos
   decididos por você.
2. `principios-de-codigo`: reuso, eficiência e limite do conservadorismo.
3. `time-de-agentes` e `agents/worker.md`: tabela por tipo de fatia, campo "Skills", atritos de
   `tdd` e `diagnosing-bugs`, checklist na conferência visual.
4. `pr-reviewer`: adendo de UI, cheiros de código, linha de security-review, os dois itens de alto
   risco dos reels e os dois casos novos em `evals.md`.
5. Uma semana de uso e `medir-tokens`.
6. Pesquisa da Unslop e dos seis termos novos; `pwa-mobile.md` quando houver pranchas aprovadas.

## Pesquisa a fundo (03/12): movimento e conflitos

Cinco pesquisadores leram normas (WCAG 2.3.3 e 2.2.2), estudos (Miller 1968, Heer e Robertson 2007, Tversky 2002, Parhi 2006), design systems oficiais (Material 1 e 3, Apple, Carbon, Fluent, Atlassian, Salesforce), o código de 14 sistemas no GitHub (Primer, Polaris, Radix, shadcn, GOV.UK, USWDS, Bootstrap 3, 5 e 6) e praticantes (Emil Kowalski, Rauno Freiberg, Josh Comeau, Vercel, Sonner, Vaul, cmdk, guias de acessibilidade de jogos). As notas, com links, estão em `docs/pesquisa-movimento-2026-12-03.md`.

O que mudou no quadro:

- A prática real converge em 200 a 300 ms para a rotina e 50 a 150 ms para resposta curta. Quase todos os sistemas aceleram na saída, o que contradiz a regra 31.
- Nenhum design system restringe a animação a transform e opacity, e nenhum usa #121212 exato (a faixa vai de #0D1117 a #292929).
- No código, movimento reduzido quase sempre vira "nenhum"; a WCAG permite manter cor e opacidade e conta o blur como movimento.
- Regras novas: teste do Atlassian (se tirar não perde informação, não anima), nunca bloquear a entrada, duração cresce com a área, quique só com impulso, ação de teclado sem animação, gestos (confirmar ao soltar), dica de ferramenta com 700 ms e janela de 300 ms, padrões de toast, gaveta e busca.

Os conflitos passaram de 6 para 10 (curva da saída, movimento reduzido, duração máxima, mola e quique). A decisão é feita por checkbox no documento visual, seção "Decida os conflitos". Nenhuma skill muda antes dela.

## Decisões de 03/12

O responsável marcou a opção recomendada nos 10 conflitos. Elas substituem as regras 24, 27, 30, 31, 33 e 34 da pesquisa de 30/11 onde houver choque.

1. **O que animar:** transform e opacity por padrão. Blur, clip-path e sombra podem ficar parados num elemento isolado que anima só opacidade ou posição. Nunca animar o valor do blur, da sombra ou do backdrop-filter; cruzar dois estados prontos.
2. **Quanto animar:** por frequência. Ação frequente: só cor ou opacidade em 50–150 ms. Ação pelo teclado: sem animação. Momento raro ou importante: 200–300 ms. Se tirar não perde informação, não anima.
3. **Alvo de toque:** área de 44 px ou mais no celular (o desenho pode ser menor); nunca abaixo de 24 nem encostado em outro alvo; 48 com folga em ação principal, destrutiva ou perto da borda.
4. **Medida:** 45–75 caracteres, alvo de 65–75 em texto longo, `max-width: 75ch`.
5. **Acento e escuro:** escuro tingido entre #0D1117 e #1A1A1A, sem preto puro; um acento interativo por vista, sem contar status; a identidade vem do matiz e da tipografia.
6. **Desabilitado:** botão habilitado e validação no envio. Se precisar bloquear: `aria-disabled` focável, motivo em `aria-describedby`, contraste de 3:1 ou mais e cor por token, não opacidade.
7. **Curva da saída:** a saída acelera e dura de 60 a 75% da entrada (entra 250, sai 175 ms).
8. **Movimento reduzido:** corta deslocamento, escala, blur, parallax e zoom; mantém troca de cor ou opacidade de até 150 ms; anima só dentro de `prefers-reduced-motion: no-preference`.
9. **Duração máxima:** rotina até 300 ms; 400–500 só para tela inteira ou grande deslocamento; nunca acima de 500 em interface; gráfico que mostra dado mudando pode chegar a ~1 s.
10. **Mola e quique:** mola sem quique por padrão; quique só quando o gesto teve impulso; cor e opacidade nunca passam do ponto final.

**Exceção do PathWise:** as animações de navegação da barra inferior e a abertura de menus ficam como estão, por serem identidade visual do produto. Elas entram como exceção registrada na skill do projeto, não na `fundamentos-de-design`. O resto do PathWise se adapta às decisões acima.

**Ajuste da decisão 2 (03/12):** o responsável manteve o efeito de pressão em botões, chips, linhas e cartões, no padrão iOS: escala de 0,96 a 0,98 com escurecimento leve, imediato ao pressionar e de volta em cerca de 150 ms ao soltar, sem escala com movimento reduzido nem pelo teclado. Regra 1.2a da `movimento.md`.
