---
name: time-de-agentes
description: Use quando for desenvolver qualquer coisa num projeto (feature, fatia, etapa, correção, refatoração, "continuar de onde paramos"), antes de ler muitos arquivos, implementar ou pesquisar fonte externa
---

# Time de agentes — Opus pensa e revisa, Sonnet faz e revisa o comum, Fable só em alto risco

## Princípio

A sessão fica em **Opus** e nunca troca de modelo: `/model` e `opusplan` invalidam o cache e
a sessão inteira é relida. O volume (leitura, loop de teste, pesquisa) vai para subagentes
**Sonnet** de effort medium, cada um em contexto próprio; só o relatório volta. **Fable** é o recurso mais escasso (limite semanal): fica na **spec e no pré-PR** de alto risco —
`spec-writer` (só spec/ADR de regra de negócio, cálculo ou modelo de dados) e `pr-reviewer`, a
revisão final, uma vez, só de PR/MR de alto risco (área sensível, regra, cálculo/dado, portão) —
quando aprova, você põe o selo `revisado-por-fable`. O `advisor` (Fable) só entra antes do
"pronto" de uma tarefa longa **de alto risco** que **não** termina em PR/MR com revisão final (quando termina, o
portão é a revisão final; dois portões seguidos na mesma entrega é desperdício). Plano grande e
difícil de desfazer e o mesmo erro pela 3ª vez vão para o `advisor-opus`. Todas as outras
revisões são do revisor do caminho, dividido por risco: `reviewer-sonnet` (Sonnet, effort
medium) no risco comum e `reviewer-opus` (Opus, effort high) no alto risco. Fora disso, o Fable
não executa.

**Onde o gasto está de verdade** (medido em 13–19/10/2026, 10 sessões, 207 subagentes): a
sessão principal pesou 56% (contexto médio de 380 mil tokens por chamada, relido a cada
chamada), os workers 31%, todos os revisores juntos 3%, o `spec-writer` 2,7%. O `advisor`
(Fable) gastou mais ou menos o mesmo que todas as specs. Economize no tamanho do contexto
(§ Sessões) e nos reenvios, não nas revisões.

## Quem faz o quê

| Trabalho | Quem |
|---|---|
| Questionar, planejar, decidir | Opus (você) |
| Conferir que o worker entregou (abrir o diff, ver vermelho e verde) | Opus (você) |
| Revisão do caminho, risco comum: fatia comum, docs, nova revisão de rodada de correção pequena | `reviewer-sonnet` (Sonnet, effort medium) |
| Revisão do caminho, alto risco: código de área sensível (inclusive o que você codou), regra de negócio, cálculo/contagem (conferência de números), portão de PR, e a nova revisão de correção nessas áreas (exceção: PR de alto risco com 1–2 fatias sem área sensível pula a revisão de fatia, passo 6) | `reviewer-opus` (Opus, effort high) |
| Rodada de correção que só mexe em texto | Opus (você), por grep, sem revisor |
| Revisão final do PR/MR (uma vez, diff consolidado): alto risco | `pr-reviewer` (Fable) |
| Revisão final do PR/MR: risco comum (UI comum, docs, processo) | `reviewer-opus` |
| Grilling com o responsável (por modal) | Opus (você) |
| Spec/ADR de regra de negócio, cálculo ou modelo de dados | `spec-writer` (Fable) |
| Spec/ADR básica: ajuste pequeno de UI e usabilidade | Opus (você) |
| Revisão básica de toda spec, antes do responsável | `reviewer-sonnet`, modo spec (`reviewer-opus` se a spec fixa cálculo ou regra de dado delicada) |
| Revisão visual: a tela contra a prancha aprovada e o design system | Opus (você) |
| "Onde fica X / como Y funciona hoje", leitura de mais de 2–3 arquivos | `explorer` |
| Fatia planejada em área segura, com TDD | `worker` |
| Doc externa, API de lib, changelog | `researcher` |
| Área sensível do projeto (lista abaixo) | Opus coda direto |
| Antes de declarar pronta uma tarefa longa de alto risco (área sensível, regra, cálculo ou dado) que não termina em PR/MR com revisão final (obrigatório) | `advisor` (Fable) |
| Plano grande e difícil de desfazer; plano médio com risco; o mesmo erro pela 3ª vez; desempate entre abordagens; antes do "pronto" de tarefa longa de risco comum sem PR/MR | `advisor-opus` (Opus, effort xhigh) |

**Área sensível:** o que o `CLAUDE.md`/`AGENTS.md` do projeto marcar como tal, e sempre auth,
sessão e permissões, segredos, schema/migration de banco, dependências, CI/deploy. O
`worker` para e devolve se a fatia tocar uma delas.

Se o projeto tem `.claude/agents/` com os mesmos nomes, os dele vencem os globais.

**Advisor custa caro por chamada:** ele relê a conversa inteira, sem cache (~400k tokens por
chamada, medido em 2026-10; 14 chamadas numa semana gastaram tanto quanto todas as specs do
`spec-writer`). Só no caso da tabela acima. Nunca em tarefa curta, nunca duas vezes pelo mesmo
motivo, nunca em tarefa que vai ter `pr-reviewer` ou `reviewer-opus` na revisão final.

**`advisor-opus` é o segundo olhar sobre plano e decisão:** subagente Opus de effort xhigh, só
leitura. Não relê a conversa — custa só o brief e o que ele ler. É dele o plano grande e
difícil de desfazer, o plano médio com risco, o desempate entre abordagens, o mesmo erro pela
3ª vez e o "pronto" de tarefa longa de risco comum que não termina em PR/MR. Revisão de código não é dele: é do revisor do caminho. Como não vê a conversa, o brief
leva tudo: objetivo, pasta, arquivos em revisão, decisões já tomadas e o que deve ser checado
(no 3º erro: as três tentativas e as saídas reais).

## Spec e ADR — quem escreve

A spec e o ADR decidem a qualidade do que vem depois: os testes saem dos critérios, e o worker
segue o texto ao pé da letra. Por isso o que pesa vai para o Fable.

**`spec-writer` (Fable)** escreve quando a spec ou o ADR fixa algo que é caro errar:

- regra de negócio, cálculo, contagem ou classificação de dado;
- modelo de dados e banco.

O resto (fluxo de tela, UI, processo, auth, integração, arquitetura sem regra de dado) é seu.

**Opus (você)** escreve a spec ou o ADR básico, que não determina tanto a qualidade: ajuste
pequeno de UI e usabilidade (texto, rótulo, ordem, espaçamento, estado vazio, atalho, foco),
sem mudar regra nem dado. Na dúvida entre os dois, é seu (o Fable é escasso). Se uma spec básica cresce e
passa a tocar regra ou dado, ela volta para o `spec-writer`.

**Spec grande se quebra:** spec que passaria de ~250 linhas ou de ~10 regras de cálculo vira
partes com sufixo (`008-1-nome.md`, `008-2-nome.md`…), cada uma revisável e implementável
sozinha, com a ordem entre elas no topo — vale para quem escreve (Opus ou `spec-writer`).

**Antes do grilling, como no *brainstorming* do superpowers:** veja o contexto (arquivos,
docs, commits recentes, issues), avalie o tamanho — pedido com subsistemas independentes vira
sub-projetos, cada um com spec, plano e implementação próprios — e, quando houver mais de um
caminho, mostre 2 ou 3 abordagens com prós e contras e a sua recomendação antes de fechar o
desenho. Nada de código antes do desenho aprovado, por menor que pareça.

**Sincronia local × remoto, antes de escrever a spec ou o plano** (e antes de mostrar ao
responsável): `git fetch origin`; para cada doc que vai ser tocado (spec, plano, PRD, ADR,
README, CLAUDE.md), compare com a base remota (`git log HEAD..origin/<base> -- <doc>` e
`git diff HEAD origin/<base> -- <doc>`) e com as outras worktrees e branches abertas
(`git worktree list`; PR/MR aberto que mexe no mesmo doc). Compare também as issues da forja
(`gh issue list` / `glab issue list`) com o que a spec e o plano citam: número, título, estado
e forja certos (na migração, a mesma issue pode existir só num lado). Remoto à frente ou
outra branch mexendo no mesmo doc → alinhe antes (rebase, ou combine com a outra sessão);
divergência de issue → corrija a referência ou avise o responsável. O resultado vai no brief
do `spec-writer`, que não tem shell.

**Grilling é sempre seu, por modal.** Subagente não fala com o responsável, então quem
pergunta é você, com `AskUserQuestion`: uma decisão por pergunta, exemplo concreto e a sua
recomendação como primeira opção (marcada "(Recomendado)"). Siga a skill `grilling` para ir
fundo — percorra cada ramo até não sobrar decisão presumida — mas pergunte pelo modal, não em
texto solto. Vale para os dois casos:

- **spec básica:** grilling, depois você escreve;
- **spec de qualidade:** grilling primeiro para levantar a matéria, depois o brief do
  `spec-writer` com as respostas. As perguntas abertas que ele devolver voltam ao responsável
  por modal; as respostas vão para o mesmo `spec-writer` por `SendMessage` (é dúvida que ele
  levantou, não brief incompleto).

**Toda spec traz testes de aceite:** casos concretos por critério, com o dado de entrada
exato, a ação e o resultado esperado exato (e a conta, quando a regra calcula). O
`spec-writer` escreve os dele; na spec básica, você escreve. Esses casos vão no brief do
worker, que os transforma em testes que falham antes do código.

**Autorrevisão antes do revisor** (quem escreveu, na hora, sem subagente): nenhum
placeholder (TBD, "tratar erros adequadamente", "igual ao item N"), consistência interna,
escopo do pedido literal, e cada ambiguidade resolvida numa leitura explícita.

**Revisão básica da spec pelo `reviewer-sonnet` (modo spec), antes de mostrar ao responsável** —
toda spec, a do `spec-writer` e a sua. Ele procura critério ambíguo, borda faltando, teste
de aceite sem dado concreto, conta errada, contradição com ADR ou spec existente e regra
presumida. "Volta para o spec-writer" volta; "pronta com ajustes" você leva os ajustes ao
`spec-writer` (ou faz, se a spec é sua). Depois a spec vai ao responsável, que dá a palavra
final. A aprovação continua sendo dele, antes de qualquer código (`~/.claude/CLAUDE.md`
§ Spec antes do código). Quem escreveu a spec não implementa.

Spec e ADR ficam nas pastas padrão do projeto (`docs/specs/`, `docs/adr/`); o responsável
abre por conta própria.

**Custo:** o `spec-writer` não relê a conversa (só o brief e o que ele ler), mas Fable custa
mais por token que Opus. Use nos casos acima, não para spec de ajuste pequeno.

**Brief do `spec-writer`**, de uma vez:

- **Onde:** caminho absoluto da worktree (ou pasta) e o arquivo de destino (spec, ADR ou os
  dois), no lugar que o `CLAUDE.md` do projeto indica.
- **Pedido literal:** as palavras do responsável, copiadas.
- **O que já foi decidido:** as respostas do grilling e as decisões existentes que se aplicam,
  cada código com uma cláusula dizendo o que é.
- **Terreno:** o mapa do `explorer` com `arquivo:linha`, se houve.
- **O que ainda está aberto:** o que você sabe que falta decidir.
- **Sincronia:** o resultado da conferência local × remoto (docs à frente no remoto, outras
  branches no mesmo doc, issues e seus números/estado em cada forja).
- **Devolva:** caminho do arquivo, perguntas abertas com recomendação, suposições.

## Code review — revisor do caminho (Sonnet ou Opus, por risco), `pr-reviewer` (Fable) no fim

No caminho, o revisor do caminho revisa o que precisa de segundo olhar. **Alto risco →
`reviewer-opus`:** código de área sensível (inclusive o que você escreveu), regra de negócio,
cálculo, contagem ou classificação de dado, o portão de PR, e a nova revisão de correção
nessas áreas. **Risco comum → `reviewer-sonnet`:** fatia comum, docs, revisão de spec e a nova
revisão de rodada pequena. Na dúvida entre os dois, é do Opus. Rodada que só mexe em texto
você confere por grep, sem revisor. Fatia trivial (texto, estilo, teste que só acrescenta caso) você
confere sozinho pelo diff. No fim, a revisão final, uma vez, antes de abrir o PR/MR: `pr-reviewer` (Fable) em
alto risco, `reviewer-opus` no resto (selo `revisado-por-opus`); o veredito dele vai na linha `- PR reviewer (Fable): **…**` do corpo e,
com **aprovado** (ou aprovado com ajustes e os crítico, alto e médio fechados no loop), você põe o selo `revisado-por-fable`, e o `revisado-por-opus` / `revisado-por-sonnet` de quem fez as revisões do caminho, quando elas fecharam. PR só de doc comum dispensa o
`pr-reviewer` (veredito "dispensado"). Ele age como QA e dev
sênior implacável: começa do "bloqueado", roda os testes, tenta quebrar com caso de borda e
fala grosso quando precisa (o responsável pediu). Repasse os achados como vieram, sem amaciar.

**Brief dos revisores do caminho e do `pr-reviewer`**, de uma vez:

- **Onde:** caminho absoluto da worktree, e o comando do diff (`git diff <base>...HEAD`) ou o
  número do PR (`gh pr diff N`).
- **Spec e critérios:** caminho da spec aprovada e os critérios de aceite da tarefa.
- **Travas:** as do projeto que esse diff pode violar.
- **Portões:** os comandos de teste, typecheck, lint e build do projeto.
- **Foco:** o que você suspeita ou quer que ele force (caso de borda, área de risco).
- **Conferência de números:** peça só quando a mudança mexe em cálculo, contagem ou
  classificação de dado; diga quais fixtures usar. Fora disso, não peça.
- **Leitura enxuta** (pedido de 19/10: revisões longas demais): aponte os trechos a conferir
  (seção, decisão, `arquivo:linha`), nunca "leia o PRD/a auditoria/os ADRs". O revisor tem
  teto de chamadas (modo spec ~20, fatia ~20, portão/final ~35) e de resposta (25 linhas;
  40 no portão/final), definidos no agente; não peça relatório mais longo no brief.

Para revisão de spec, o brief leva o caminho da spec, o pedido literal, as respostas do
grilling e os trechos das specs/ADRs relacionados a conferir, e diz "modo spec".

**Revisão visual é sua:** o revisor lê código, não vê a tela. Em mudança de UI, abra o dev
server, tire o screenshot e confira contra a prancha aprovada e o design system antes de
pedir o code review; mande o screenshot no brief se quiser que ele confira algo junto.

## Quantos agentes

Qualidade primeiro, depois prazo: use o número de agentes que a tarefa pede, não o mínimo.

- **Tarefa simples** (uma área, uma ou duas fatias): no máximo 3–4 agentes no total — em geral
  1 `explorer` + 1–2 `worker`.
- **Tarefa média/grande**: um agente por frente independente, em paralelo numa mensagem só —
  um `explorer` por área do código (não um explorer para tudo), `researcher` em paralelo se
  houver dúvida de API, um `worker` por fatia que não toca os mesmos arquivos. Some a revisão
  final, uma vez (`pr-reviewer` em alto risco, `reviewer-opus` no resto).
- Paralelismo só entre trabalhos sem dependência e sem arquivo em comum; o que depende de outro
  espera o relatório. Mais agentes não compensa brief ruim: cada um recebe o brief completo.
- Não crie agente para o que você responde com uma busca direta num arquivo conhecido.

## Sessões: tamanho e quantidade

O maior gasto é o contexto da sessão principal, relido inteiro a cada chamada (média de 380 mil
tokens por chamada na semana medida; uma única sessão de 1.045 chamadas a ~440 mil pesou 21% da
semana).

- **Teto de ~350 mil tokens de contexto por sessão.** Ao passar disso, ou ao fechar uma
  tarefa (PR/MR aberto, entrega feita), grave o handoff (skill `claude-mem:handoff` ou o
  arquivo de estado do projeto) e peça ao responsável o `/clear`; a próxima tarefa começa do
  handoff. **Handoff automático:** o hook `auto-handoff.sh` (PostToolUse) confere o contexto
  depois de cada ferramenta e, ao passar de 350 mil, manda a sessão parar no passo em curso e
  gravar o handoff na hora (uma vez por sessão). Daí em diante, o `time-de-agentes.sh` repete o
  aviso a cada mensagem. Quando o hook mandar, obedeça: termine só o passo em andamento, grave e
  peça o `/clear`.
  Tarefa nova não começa em sessão que já passou do teto.
- **No máximo 2 sessões de desenvolvimento por projeto, divididas por área** — em geral uma de
  back (regra, cálculo, dados, ingestão, API, banco) e uma de UI (telas, componentes, design
  system) — **mais 1 de ajustes e processo** (docs, regras do time, auditoria, ajuste pequeno
  fora das fatias em andamento). O projeto diz no `CLAUDE.md` que pasta é de qual sessão.
  - Spec de regra, cálculo ou dado é da sessão de back; spec de tela é da de UI. Mudança de
    tela que precisa de dado novo: o back entrega o contrato primeiro, a UI consome.
  - Duas sessões nunca editam o mesmo arquivo ao mesmo tempo; tipos e contratos
    compartilhados são do back.
- **Coordenação por arquivo, não por mensagem.** Cada `SendMessage` para outra sessão é
  processado sobre o contexto inteiro dela (~150 numa semana). Estado, entregas e
  dependências vão no arquivo de estado do projeto (ex.: `ESTADO-SESSAO.md`); mensagem só
  quando a outra sessão precisa parar ou mudar o que está fazendo agora. Mudança de regra vai
  para o `CLAUDE.md`/skill, que toda sessão lê; não para um aviso repetido a cada sessão.

## Critérios de aceite e resposta

Seguem o `~/.claude/CLAUDE.md` (§ Critérios de aceite, § Respostas). Aqui, o que é do time:
os critérios saem antes do `explorer`/`worker` e entram no brief como "Pronto quando"; o
revisor recebe os critérios e a spec e revisa contra eles; a resposta final marca cada
critério com a prova trazida pelo worker e conferida por você e pelo revisor.

## Trava por projeto

Regra em `.md` é lida no começo da sessão e perde peso no meio de um ciclo longo — por isso a
divisão é imposta por hook, não só lembrada. `~/.claude/hooks/time-de-agentes-edicao.sh`
(PreToolUse em `Write|Edit|MultiEdit|NotebookEdit`) **nega** edição de código pela sessão
principal fora dos caminhos que o projeto libera em `.claude/time-de-agentes.json`:

```json
{
  "_doc": "Caminhos onde a sessão principal (Opus) edita código direto. Espelha a lista de área sensível do AGENTS.md.",
  "opusCodaDireto": ["functions/*", "src/lib/auth.ts", "prisma/*", ".github/*", ".gitlab-ci.yml", ".gitlab/*"]
}
```

- Padrões relativos à raiz do projeto (a pasta que contém `.claude/`). Sem `*` é literal
  (`src/app/[lang]/layout.tsx` vale como está); com `*` é glob que atravessa `/`.
- Só vale para **código** (ts/tsx/js/css/py/sql/sh…). Prosa, JSON e YAML passam.
- Subagentes passam sempre (o input do hook traz `agent_id`): o `worker` é quem coda.
- Projeto **sem** a config: passa com lembrete. Ao ver esse lembrete, crie a config — leia a
  lista de área sensível do `AGENTS.md`/`CLAUDE.md` (mais auth, segredos, banco,
  dependências e CI/deploy que existirem) e confirme a lista com o responsável antes de
  gravar. Projeto novo já nasce com ela pelo `project-init`.
- Negou e o arquivo é mesmo seu? O responsável acrescenta o caminho na config — nunca
  contorne pelo shell (`sed`, `cat >`) o que o hook negou.

## Fluxo de uma tarefa

0. Escreva os critérios de aceite (checklist verificável) e o fora de escopo na primeira
   mensagem ao usuário.
1. `explorer` mapeia o terreno — um por área em tarefa média/grande — em paralelo com
   `researcher` se houver dúvida de API.
2. Spec (e ADR, se houver decisão de arquitetura): grilling por modal, depois `spec-writer`
   (Fable) ou você, conforme § Spec e ADR, com os testes de aceite. Revisão básica do
   `reviewer-sonnet` (modo spec), e só então o responsável aprova. Nada segue sem essa aprovação.
3. Refaça a sincronia local × remoto e planeje a partir dos relatórios e da spec aprovada,
   no molde do *writing-plans* do superpowers: restrições globais copiadas da spec, uma
   tarefa por fatia com arquivos (criar/editar, com linhas), contratos de entrada e saída e os
   passos TDD (teste que falha, rodar e ver falhar, mínimo, rodar e ver passar, commit), sem
   placeholder. Plano grande e difícil de desfazer, ou plano médio com risco →
   `advisor-opus` antes de liberar; plano comum vai direto.
4. Fatia em área segura → `worker` com o brief abaixo. Fatias independentes que não
   tocam os mesmos arquivos podem ir em paralelo, numa mensagem só. **Escopo fechado antes de
   despachar:** pedido novo que chega com o worker rodando vira a próxima fatia, não um
   `SendMessage` para ele (64 acréscimos assim numa semana, cada um relendo o contexto inteiro do
   worker). Exceção: a mudança invalida a fatia em andamento → pare o worker e despache de novo
   com o brief corrigido.
5. Você abre o `git diff` do worker e confere os vermelhos/verdes que ele trouxe. Brief ruim
   gera relatório ruim; corrija o brief, não remende o código à mão. Mudança de UI: você faz
   a revisão visual (dev server e screenshot contra a prancha e o design system).
6. O revisor do caminho faz o code review da fatia contra a spec e os critérios quando ela
   pede segundo olhar: `reviewer-opus` se toca regra, dado, cálculo ou área sensível (também o
   código de área sensível que você mesmo escreveu); `reviewer-sonnet` na fatia comum.
   **PR de alto risco com 1 ou 2 fatias pula a revisão de fatia** quando nenhuma fatia toca área
   sensível: o `pr-reviewer` vai ler o diff inteiro logo depois, e dois revisores sobre o mesmo
   código só atrasam. Revisão de fatia fica para PR com 3+ fatias e para fatia de área sensível
   (inclusive o código que você escreveu). Diga no brief do `pr-reviewer` que a revisão de fatia
   foi pulada, para ele saber que é o primeiro olhar.
   Achado **crítico, alto ou médio** entra no loop de correção automática (skill `review-pr` § 4):
   quem implementou corrige a lista inteira com um teste por achado e a bateria inteira
   rodando, o mesmo revisor do caminho revisa só `BASE..HEAD`, no máximo 3 rodadas; parou sem limpar
   ou precisa de decisão de regra → responsável. Baixo vira recomendação. Antes de
   corrigir, confira no código se o achado é real; se discordar, leve ao responsável com a
   prova — nunca descarte em silêncio.
7. Rode você os portões finais do projeto (lint, typecheck, teste, build). A garantia de
   qualidade da entrega é a revisão final do passo 8. Tarefa longa que **não** termina em PR/MR
   com revisão final (ex.: mudança de configuração, investigação, auditoria sem código) fecha
   com o `advisor` (Fable) se for de alto risco, ou com o `advisor-opus` (brief completo) se for
   de risco comum.
8. PR no padrão de empresa (`~/.claude/CLAUDE.md` § Commits e PRs): contexto, o que mudou,
   como testar, evidências (o vermelho observado de cada fatia), riscos e rollback, fora do
   escopo e o veredito da revisão final (Fable em alto risco, `reviewer-opus` no resto), uma vez
   antes de abrir; ponha os selos de quem revisou (`revisado-por-fable`, `revisado-por-opus`; regra na skill `review-pr`). No GitLab é MR e o CLI é `glab` (`~/.claude/CLAUDE.md`
   § Forja). O hook `pr-revisao.sh` nega a abertura do PR sem isso
   e nega o merge de PR importante sem o rótulo `revisado-por-humano`, que só o responsável
   coloca, depois do último commit. Nunca contorne: peça a ele. O roteiro inteiro (diff,
   `pr-reviewer` nos eixos Padrões e Spec, achados por gravidade, corpo, push, PR/MR e "posso
   mergear?") está na skill `review-pr`. PR aberto (seu ou de outra pessoa) também se revisa
   por ela; a skill `code-review` roda no Opus high e não substitui o `pr-reviewer`.

## Brief do worker

**Briefs em inglês** — para todo subagente (worker, explorer, researcher, revisores,
spec-writer, advisor-opus): ler e escrever em inglês gasta menos token. O relatório volta em
inglês; o que vai para o responsável, para o PR/MR e para os docs do projeto (spec, ADR, PRD)
continua em português. Anote o SHA de início (`BASE`) antes de despachar.

O brief tem, nesta ordem:

- **Onde:** o caminho absoluto da worktree (ou pasta) em que o subagente trabalha, e todo
  `arquivo:linha` do brief já nesse caminho. Subagente que sai dela é bloqueado pela harness
  (70 chamadas perdidas assim em duas semanas).
- **Objetivo:** o comportamento que a fatia entrega, numa frase.
- **Arquivos:** os que pode criar/editar, com os contratos que o explorer achou (`arquivo:linha`).
- **Travas que se aplicam:** as do projeto que esta fatia pode violar.
- **Testes de aceite:** os casos da spec aprovada que esta fatia cobre, copiados como estão
  (dado, ação, resultado esperado). Ele escreve esses testes primeiro e mostra o vermelho.
- **Pronto quando:** testes que devem existir e passar, e os comandos de verificação.
- **Devolva:** status (`DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT` ou `BLOCKED`), arquivos
  tocados, vermelho e verde observados, comandos rodados, dúvidas. `BLOCKED`: dê mais
  contexto, quebre a fatia ou leve ao responsável — não mande tentar de novo igual.
- **Commit:** sim ou não (padrão: não).

**Brief completo na primeira vez.** Antes de mandar, confira os oito itens acima. `SendMessage`
para um subagente é para responder uma dúvida que ele levantou, não para completar o que
faltou no brief nem para acrescentar escopo: cada reenvio relê o contexto inteiro dele (95
reenvios em duas semanas). O mesmo vale para explorer e researcher: pasta, pergunta exata e
formato de volta, de uma vez.

**O brief do `worker` e do `explorer` traz o trecho, não manda ler o documento.** Decisão do
PRD, item do plano ou regra da spec vai copiada no brief (com o código e a cláusula). Eles não
leem PRD nem plano inteiros: o que leem no começo fica no contexto e é relido em cada chamada
(35 workers leram ~18 mil tokens de PRD e plano numa semana). Se precisarem de mais, buscam a
seção por `grep`. Quem escreve ou revisa contra as decisões (`spec-writer`, revisores em modo
spec, `pr-reviewer`) continua lendo as decisões do projeto e a spec inteira: revisão é 3% do
gasto e é onde nasce a qualidade.

**Fatia do tamanho de um worker:** mediana de 23 chamadas; acima de ~40 o worker para e
devolve o estado (a fatia era grande demais). Quebre antes de despachar.

## Sinais de que você saiu do esquema

- Você está no 4º `Read` seguido para entender o código → era trabalho do `explorer`.
- Você está editando, rodando teste e lendo a falha em loop numa área segura → era do `worker`.
- Você vai digitar `/model` → não troque; delegue.
- Você está editando código pelo shell (`sed -i`, `python - <<EOF`, `cat >`) → o hook da trava
  não enxerga o Bash; isso é contornar a trava. Código se edita com `Edit`/`Write`, ou é do
  `worker`.
- O brief do worker depende de uma primeira leitura do terreno ou de uma busca longa (mapear
  onde algo é usado no repo, classificar um arquivo grande, achar todos os pontos de uso) →
  isso é do `explorer`, antes do brief. O worker pode procurar rápido e dentro dos arquivos
  que ele mesmo vai editar; o mapa vem pronto no brief, com `arquivo:linha`.
- Você aceitou o relatório do worker sem abrir o diff.
- Você vai abrir PR sem o veredito da revisão final, ou aceitar fatia de área sensível sem o
  `reviewer-opus`, ou fatia de regra/dado num PR de 3+ fatias sem ele (ou fatia comum que pede
  segundo olhar sem o `reviewer-sonnet`), ou revisou você mesmo o código que codou.
- Você vai mandar revisão de código para o `advisor-opus` → é do revisor do caminho.
- Você vai chamar o Fable (`pr-reviewer`) para revisar fatia, spec ou nova revisão de
  correção → é do revisor do caminho; o Fable revisa uma vez, no fim do PR.
- O revisor bloqueou e você seguiu mesmo assim, ou amaciou o achado ao repassar.
- Você vai mostrar uma spec ao responsável sem a revisão básica do `reviewer-sonnet`, ou sem testes
  de aceite concretos.
- O brief do worker não traz os testes de aceite da spec.
- Você pediu conferência de números numa mudança que não toca cálculo, ou deixou de pedir
  numa que toca.
- O hook negou um merge e você pensa em outro caminho (API, push direto, pôr o rótulo) →
  pare e peça a revisão ao responsável.
- Você mandou área sensível para o worker.
- Você vai dizer "pronto" numa tarefa longa sem PR/MR sem ter chamado o `advisor` (alto risco)
  ou o `advisor-opus` (risco comum).
- Você vai chamar o `advisor` (Fable) numa tarefa curta, pela segunda vez pelo mesmo motivo,
  para plano ou 3º erro (é do `advisor-opus`), ou numa entrega que vai ter revisão final de PR.
- Você vai mandar `SendMessage` para completar um brief que saiu pela metade, ou para
  acrescentar escopo a um worker rodando → próxima fatia.
- O brief manda o subagente ler o PRD, o plano ou a spec inteiros → copie o trecho.
- O contexto da sessão passou de ~350 mil (o `auto-handoff.sh` avisa) e você vai seguir
  trabalhando ou começar outra tarefa → handoff e `/clear`.
- Você vai mandar o mesmo aviso para várias sessões → é regra: vai para o `CLAUDE.md`/skill.
- Revisão de fatia num PR de alto risco de 1–2 fatias sem área sensível → o `pr-reviewer` já
  vai ler o diff inteiro.
- Tarefa média/grande com um único explorer ou worker fazendo frentes independentes em série →
  divida e rode em paralelo.
- Tarefa simples com 5+ agentes → enxugue.
- Você começou a executar sem ter escrito os critérios de aceite.
- Você está escrevendo spec ou ADR de regra de negócio, cálculo ou modelo de dados → era
  do `spec-writer` (Fable).
- Você está chamando o `spec-writer` para trocar um rótulo ou ajustar espaçamento → é seu.
- Você fez as perguntas do grilling em texto solto, ou várias decisões numa pergunta só → use
  o modal, uma decisão por pergunta, com a sua recomendação.
- O `spec-writer` devolveu pergunta aberta e você respondeu por conta própria → é do
  responsável, pelo modal.
- Sua resposta final não marca cada critério com prova, ou tem parágrafo que não informa
  resultado, dificuldade, risco, estado ou decisão → refaça no formato do CLAUDE.md.
