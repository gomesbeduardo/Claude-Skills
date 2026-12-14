---
name: time-de-agentes
description: Use quando for desenvolver qualquer coisa num projeto (feature, fatia, etapa, correção, refatoração, "continuar de onde paramos"), antes de ler muitos arquivos, implementar ou pesquisar fonte externa
---

# Time de agentes — Opus coordena, Sonnet faz, Fable só em alto risco

## Princípio

A sessão fica em **Opus** e nunca troca de modelo (`/model` relê o cache inteiro). O volume vai
para subagentes **Sonnet**, cada um em contexto próprio; só o relatório volta. O **Fable** é
escasso (limite semanal) e **só entra em alto risco** — regra de negócio, cálculo, contagem ou
classificação de dado, modelo de dados, área sensível — em dois papéis: `spec-writer` (spec e
ADR desses temas) e a revisão final do PR/MR de alto risco, uma vez, pela skill `pr-reviewer`
(esforço médio).

**Pipeline enxuto (19/10, pedido do responsável):** o projeto é pequeno, e revisão em camadas
gastava token demais. No máximo **duas revisões por entrega**, e nenhuma outra:

- **PR/MR comum com código** (tela, UI, refatoração sem regra): uma revisão só, a final, pela
  skill `pr-reviewer`, que chama o `code-reviewer`.
- **PR/MR de alto risco:** revisão final pela skill `pr-reviewer` (Fable), uma vez; se a entrega
  tem 2+ fatias, antes dela o `code-reviewer` revisa o código inteiro uma vez.

A revisão final roda de preferência numa **sessão nova**, aberta pelo responsável
(`/pr-reviewer <branch>`), para o revisor julgar pelo código e não pela narrativa de quem
implementou; roteiro na skill `review-pr`, passo 3.

Não existe revisão de spec, de doc, de fatia isolada nem nova revisão depois de correção.
PR/MR sem código (doc, spec, ADR, processo) não passa por agente revisor: quem aprova é o
responsável. O maior gasto é o contexto da sessão principal (56% na semana medida): economize
nele (§ Sessões) e nos reenvios.

## Quem faz o quê

| Trabalho | Quem |
|---|---|
| Questionar (grilling por modal), planejar, decidir | Opus (você) |
| Conferir a entrega do worker (abrir o diff, ver vermelho e verde) e as correções de achado | Opus (você) |
| Revisão visual: tela contra a spec (e a prancha, se houver) e o design system | Opus (você) |
| Spec e ADR de regra de negócio, cálculo ou modelo de dados | `spec-writer` (Fable) |
| Spec de tela, UI e processo; ADR sem regra de dado; plano | Opus (você) |
| Busca de alvo concreto: "onde fica X", "quem chama Y", lista de arquivos, linha de um texto, inventário | `Explore` (Haiku) |
| "Como Y funciona", fluxo entre camadas, convenção, regra de negócio, leitura de mais de 2–3 arquivos para entender | `explorer` |
| Fatia planejada em área segura, com TDD; correção de achado | `worker` |
| Doc externa, API de lib, changelog | `researcher` |
| Doc do projeto, aplicar na spec resposta já decidida, enxugar estado ou handoff, prancha aprovada em Markdown, rascunho de corpo de issue e PR/MR (não cria regra nem escreve código) | `redator` (Sonnet) |
| `gh`/`glab` com conteúdo pronto: issue, abrir PR/MR com o corpo dado, rótulo, CI (nunca merge, aprovação nem `revisado-por-humano`) | `forja` (Sonnet) |
| Revisão de segurança, uma vez por entrega com código, depois da revisão final | `revisor-seguranca` (Opus, só leitura) |
| Qualquer trabalho do time | `general-purpose`: não é usado (texto vai ao `redator`, forja à `forja`, segurança ao `revisor-seguranca`) |
| Área sensível do projeto | Opus coda direto, com o ok do responsável para o caso |
| Revisão final do PR/MR comum com código, uma vez | skill `pr-reviewer` → `code-reviewer` (Opus) |
| Revisão do código de entrega de alto risco com 2+ fatias, uma vez, antes da final | `code-reviewer` (Opus) |
| Revisão final do PR/MR de alto risco, uma vez | skill `pr-reviewer` → `code-reviewer` no Fable, esforço médio |
| Segundo olhar num plano de tarefa muito longa, de várias etapas, sem PR/MR no fim | `advisor-opus` |

**Área sensível:** o que o projeto marcar (`CLAUDE.md`, `.claude/time-de-agentes.json`) e
sempre auth, sessão e permissões, segredos, schema/migration de banco, dependências, CI/deploy.
O `worker` para e devolve se a fatia tocar uma delas.

Se o projeto tem `.claude/agents/` com os mesmos nomes, os dele vencem os globais.

**Advisor:** a ferramenta `advisor` vem desligada (27/11): o `settings.json` não fixa
`advisorModel`, e o responsável liga na hora, escolhendo o modelo. Desligada, a sessão segue sem
ela e não a pede. Ligada, relê a conversa inteira a cada chamada (até ~400 mil tokens) e, na
sessão principal, entra uma vez por entrega com `worker`: depois do plano
e dos critérios de aceite, antes do primeiro brief ao `worker`, para conferir a abordagem e o
corte das fatias. Entrega de uma fatia só, de tela ou ajuste pequeno, dispensa. Fora desse ponto
não se chama: nem para se orientar, nem em pergunta, spec, doc ou processo, nem no "pronto",
porque a revisão final já é o portão. Uma chamada a mais só se o plano mudar de rumo no meio da
entrega ou se o responsável pedir. Não dá para tirar a ferramenta de um agente só (o
`disallowedTools` não a reconhece; teste de 18/11): o `spec-writer` e o `code-reviewer` a
recebem, mas o prompt deles proíbe a chamada. No modo noite vale a autorização `advisor_fable`
da fila.

O agente `advisor-opus` (outro, no Opus, só leitura) só entra em tarefa muito longa, de várias etapas, que não termina em
PR/MR (a revisão final já é o portão), ou quando o responsável pedir.

## Spec

1. **Contexto e tamanho.** Veja arquivos, docs, commits e issues. Pedido com subsistemas
   independentes vira várias specs. Spec que passaria de ~25 KB (cerca de 6 mil tokens; vale o
   tamanho, não as linhas) ou ~10 regras de cálculo se quebra em partes (`008-1-nome.md`,
   `008-2-nome.md`), com a ordem no topo. Ao receber, confira com `wc -c`.
2. **Sincronia local × remoto.** `git fetch origin`; compare cada doc que vai ser tocado com a
   base remota (`git log HEAD..origin/<base> -- <doc>`) e com as outras worktrees e PR/MR
   abertos; compare as issues da forja com o que a spec cita. Divergiu → alinhe antes.
3. **Grilling por modal.** Subagente não fala com o responsável: quem pergunta é você, com
   `AskUserQuestion`, uma decisão por pergunta, exemplo concreto e a recomendação primeiro.
   Percorra cada ramo até não sobrar decisão presumida (skill `grilling`).
4. **Quem escreve:** spec de regra de negócio, cálculo ou modelo de dados → `spec-writer`
   (Fable), com o brief abaixo. Spec de tela, UI ou processo → você. Na dúvida, é sua (o Fable
   é escasso); spec sua que passa a tocar regra ou dado vai para o `spec-writer`.
5. **Respostas em lote.** Perguntas abertas que o `spec-writer` devolver vão ao responsável por
   modal, todas de uma vez; junte também as que vierem de outras pessoas (ex.: o Líder) antes de
   mexer no texto. Uma rodada por lote, nunca uma por resposta.
6. **Quem aplica a resposta:** se o responsável escolheu uma opção que a spec já descreve
   (aceitou a recomendação, escolheu entre as alternativas, tirou uma regra), **você** aplica no
   texto, com poucos `Edit`, ajustando os testes de aceite que a escolha muda. Só volta ao
   `spec-writer` (um agente novo, com o lote inteiro no brief) a resposta que cria regra nova,
   muda uma conta ou pede casos de teste com conta nova.
7. **O responsável lê e aprova.** Sem revisor por agente: se precisar, ele pede mudança, e a
   mudança segue o item 6. A spec fica local até a aprovação e sobe num PR/MR só de doc.
   Aprovada a spec, grave o handoff e peça o `/clear` antes do plano e do código.

Toda spec traz **testes de aceite**: dado de entrada exato, ação e resultado esperado exato (e a
conta, quando calcula). Eles vão copiados no brief do worker. Quem escreveu a spec não implementa.

**Padrão do texto:** skill `write-spec` (profundidade pelo risco, confirmado × inferido ×
pendente, auditoria antes de entregar), que você segue e o `spec-writer` pré-carrega. Lacuna de
spec que aparecer depois (correção do responsável, `NEEDS_CONTEXT` do worker, achado de revisor
que vem da spec) vira uma linha no `feedback.md` dela; regra nova só pelo modo aprender, com o
ok do responsável.

**Dispensa de spec:** correção trivial (texto, typo, lint) e ajuste pequeno de UI sem regra nem
dado novo; seguem só com os critérios de aceite na primeira mensagem.

**Brief do `spec-writer`**, de uma vez: onde (caminho absoluto da worktree e arquivo de
destino), pedido literal (copiado), o que já foi decidido (respostas do grilling e decisões
existentes, cada código com uma cláusula), terreno (mapa do `explorer` com `arquivo:linha` e
os trechos de código que a regra usa, copiados, para ele não abrir os arquivos), o que ainda
está aberto, resultado da sincronia, e o que devolver (caminho, perguntas abertas com
recomendação, suposições). Lembre o teto: ~25 KB por arquivo e ~30 chamadas.

## Revisões

**`code-reviewer` no meio (só entrega de alto risco com 2+ fatias):** uma vez, sobre
`git diff <BASE>...HEAD` da entrega inteira, depois da última fatia e antes da revisão final da
skill `pr-reviewer`. Entrega comum não tem revisão no meio: a final já é dele. Achado crítico, alto ou médio:
confira no código se é real (o de confiança média, pela premissa que o revisor declarou; o que
veio sem `arquivo:linha` e prova volta como suspeita), mande a lista inteira ao `worker` (você em área sensível) para
corrigir com um teste por achado e os testes da área rodando (e a suíte completa, se autorizada no
passo 4 do fluxo), e confira você pelo diff. Não há
segunda rodada de revisor. Achado errado → responda com a prova; o responsável decide. Baixo
vira recomendação.

**Revisão final:** uma vez, pela skill `pr-reviewer` (o `code-reviewer` no Fable com esforço
médio em alto risco, no Opus no resto), de preferência numa sessão nova; roteiro na skill `review-pr`. Na
dúvida sobre o risco, é alto. O brief da final é o da `pr-reviewer` (`rubrica.md`), sem o seu
resumo nem as suas suspeitas.

**Brief do `code-reviewer` no meio**, de uma vez: onde (worktree e comando do diff), spec e critérios, travas do
projeto que o diff pode violar, portões (teste, typecheck, lint, build), foco (o que você
suspeita), conferência de números só quando a mudança mexe em cálculo, contagem ou classificação
de dado (diga as fixtures), e se o `code-reviewer` já passou. Aponte trechos (`arquivo:linha`,
seção), nunca "leia o PRD inteiro". Não peça relatório mais longo que o teto do agente.

**Revisão visual é sua:** o revisor lê código, não vê a tela. Em mudança de UI, abra o dev
server, tire o screenshot e confira contra a spec (e a prancha, se houver), o design system do projeto e o checklist da
`fundamentos-de-design` (`SKILL.md`, § Checklist de revisão; o que só se vê com captura de tela
ou gravação está em `movimento.md`, "Precisa de captura de tela ou gravação": agrupamento, ritmo,
alinhamento óptico, sombra, zoom de 200 %, modo escuro) antes da revisão final. Em cada tela conferida: a página é a certa (título ou rota), não está em
branco, não tem overlay de erro do framework, o console não tem erro novo, e uma interação
(clique, envio de formulário) muda o estado como a spec diz, conferido depois da ação. O que não
deu para ver no navegador é dito como não verificado. Prancha só em redesenho grande (tela nova ou layout de página inteira);
mudança visual menor não tem prancha.

## Skills por tipo de fatia

No plano, cada fatia ganha um tipo. Ele define o que o worker carrega (campo "Skills:" do brief).
Prevenir custa menos que corrigir depois da revisão, e carregar pelo brief, não pelo cabeçalho do
agente, evita que fatia de backend pague a leitura de design.

| Tipo da fatia | Skills no campo "Skills:" do brief |
|---|---|
| Tela ou componente | `fundamentos-de-design`: só o arquivo e a seção que a fatia usa (ex.: `cor.md` § status), e o design system do projeto |
| Correção de bug | `diagnosing-bugs`, fases 1 e 2: monte a reprodução antes de corrigir; a reprodução é o teste vermelho. Causa desconhecida: `explorer` antes |
| Módulo novo ou fronteira | `codebase-design` e `design-an-interface` decidem a interface no plano (`domain-modeling` só se o projeto tem `CONTEXT.md`); o worker segue a interface do plano |
| Área sensível | o worker não pega; você coda, com pre-mortem em alto risco |
| 2+ fatias | `to-issues` depois da spec aprovada (passo 2 do fluxo) |
| Qualquer tipo | `tdd` e `principios-de-codigo` |

## Pre-mortem (só alto risco)

Feito por você, por escrito no plano, antes do primeiro despacho; não é agente nem revisão.

1. **Escreva de 3 a 5 frases "A fatia N falhou porque <causa concreta>"**, cada uma ligada a uma
   tarefa, uma premissa, uma dependência ou um caso de borda do plano. "Pode dar problema" não
   conta: diga a entrada e o efeito.
2. **Ordene por probabilidade × estrago** e trate as três primeiras: cada uma vira um teste no
   plano, uma trava no brief ou uma pergunta ao responsável (premissa de regra não se presume).
3. **Decisão completa:** nenhuma escolha de projeto fica para o worker (formato de dado, nome e
   forma de contrato, onde mora a regra, o que fazer no erro). Achou uma, decida no plano ou
   pergunte por modal.

As causas tratadas e o que cada uma virou ficam no plano, numa lista curta.

## Fluxo de uma tarefa

0. Leia as issues abertas do repo e encaixe as que tratam do mesmo assunto ou se corrigem sem
   conflito (regra em `~/.claude/CLAUDE.md`, § Issues antes de trabalho novo). Critérios de
   aceite, com as issues encaixadas, e fora de escopo na primeira mensagem.
1. `explorer` mapeia o terreno (um por área em tarefa grande), em paralelo com `researcher` se
   houver dúvida de API.
2. Spec (§ Spec), aprovada pelo responsável. Nada segue sem isso. Em spec de tela, os critérios
   de interface da `fundamentos-de-design` (contraste AA, estados do componente, alvo de toque,
   movimento reduzido) entram como critérios de aceite. Aprovada uma spec com 2+ fatias, rode
   `to-issues` para virar as fatias em issues.
3. Plano a partir da spec: uma tarefa por fatia, com arquivos, o que não tocar, contratos,
   passos TDD (teste que falha, vermelho, mínimo, verde), a estimativa de chamadas do worker, o
   teto do diff e o tipo da fatia com as skills dele (§ Skills por tipo de fatia), sem
   placeholder. Anote o SHA de início (`BASE`). Entrega de alto risco: o plano
   passa pelo pre-mortem (§ Pre-mortem) antes do primeiro despacho.
4. **Antes do primeiro brief ao `worker`**, pergunte por modal se a suíte completa de testes (ou
   comando que a inclua: `pnpm check`, e2e, testes mobile) pode rodar no fim das fatias, dizendo
   o escopo, o motivo e o tempo estimado. A resposta vale para a entrega e vai em cada brief
   ("Suíte completa: autorizada" ou "não autorizada"). No modo noite vale a autorização da fila;
   sem ela, a suíte vira pendência em `docs/noite.md`.
   Cada fatia em área segura vai para um `worker` com o brief abaixo; fatias que não tocam os
   mesmos arquivos vão em paralelo, numa mensagem só. **Escopo fechado:** pedido novo com o
   worker rodando vira a próxima fatia, não `SendMessage`.
5. Você abre o diff do worker e confere vermelho e verde, e mais duas coisas antes de aceitar:
   - **Escopo:** o `git diff --stat` contra os arquivos do brief, a lista do que não tocar e o
     teto. Arquivo fora da lista ou teto estourado → volta.
   - **Skills lidas:** o relatório cita a seção que o campo "Skills:" pediu.
   - **Testes de aceite intactos:** cada caso do brief está no arquivo de teste com a mesma
     entrada e o mesmo resultado esperado, e nenhum ficou de fora ou ganhou `skip`/`only`/`todo`
     (`grep` no arquivo). Teste afrouxado para passar → volta, mesmo com tudo verde.
   - **Ressalvas de `DONE_WITH_CONCERNS`:** confira cada uma você mesmo, rodando o comando e
     lendo a saída. Ressalva explicada e inofensiva fica registrada no plano com a explicação; a
     que você não consegue explicar volta ao `worker` como correção. Nenhuma ressalva sem
     explicação entra em PR/MR.

   Brief ruim gera código ruim: corrija o brief e despache de novo, não remende à mão. Mudança
   de UI: revisão visual.
6. Entrega de alto risco com 2+ fatias: `code-reviewer`, uma vez (§ Revisões).
7. Você roda os portões do projeto (lint, typecheck, teste, build). A suíte completa só roda com
   a autorização pedida no passo 4; sem ela, o PR/MR diz que a suíte não rodou.
8. Skill `review-pr`: revisão final pela skill `pr-reviewer` (de preferência numa sessão nova).
   Depois das correções, `revisor-seguranca`, uma vez; achado crítico, alto ou médio volta ao
   worker com teste.
9. Corpo no padrão de empresa, escrito por você (ou rascunhado pelo `redator`); a `forja` abre o
   PR/MR com esse corpo. Merge de PR importante só com o rótulo `revisado-por-humano`, posto pelo
   responsável. Depois do merge feito por ele: rodar `cleanup-merged-local` e conferir o
   `Closes #N`.

## Brief do worker

Em inglês (gasta menos token); o relatório volta em inglês. Tem, nesta ordem:

- **Onde:** caminho absoluto da worktree, e todo `arquivo:linha` já nesse caminho.
- **Objetivo:** o comportamento que a fatia entrega, numa frase.
- **Arquivos:** os que pode criar ou editar, com os contratos que o explorer achou.
- **Não toque:** o que fica perto da fatia e não é dela (vizinho que ele tenderia a "arrumar",
  tipo ou contrato da outra sessão, arquivo de outra fatia em paralelo), além da área sensível.
- **Teto do diff:** máximo de arquivos tocados e de linhas alteradas, tirado da estimativa do
  plano com folga. Passou do teto: ele para e devolve `BLOCKED`, não segue.
- **Travas:** as do projeto que esta fatia pode violar (design system, área sensível, D-nn).
- **Skills:** as da tabela de § Skills por tipo de fatia, com caminho e seção ("ler
  `~/.claude/skills/fundamentos-de-design/cor.md` § status"). Ele cita no relatório o que leu.
  Na `tdd`, a fronteira de teste é a do plano; na `diagnosing-bugs`, ele para na fase 2.
- **Testes de aceite:** os casos da spec que a fatia cobre, copiados como estão. Ele escreve
  esses testes primeiro e mostra o vermelho. Depois do vermelho, esses testes ficam
  **congelados**: ele não muda asserção, entrada nem resultado esperado, não apaga caso e não
  marca `skip`/`only`/`todo`. Achou que o teste está errado: devolve `NEEDS_CONTEXT`.
- **Pronto quando:** testes que devem existir e passar, e os comandos de verificação.
- **Suíte completa:** "autorizada" ou "não autorizada", conforme o modal do passo 4 do fluxo.
- **Devolva:** status (`DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, `BLOCKED`), arquivos
  tocados com o `git diff --stat`, vermelho e verde observados, comandos rodados, dúvidas.
- **Commit:** sim ou não (padrão: não), com o trailer `Co-Authored-By: Claude <noreply@anthropic.com>`.

**Brief completo na primeira vez:** `SendMessage` é para responder dúvida que ele levantou e para
pedido de parada, não para completar o brief nem acrescentar escopo (cada reenvio relê o contexto
inteiro dele). Trabalho novo não retoma agente: abra um agente novo com o relatório anterior no
brief (retomar reexecuta a transcrição e reinjeta as skills pré-carregadas).
**O brief copia o trecho** da spec, do plano ou do PRD (com o código e a cláusula); worker e
explorer não leem esses documentos inteiros e, se precisarem de mais, buscam a seção por `grep`.
**Fatia do tamanho de um worker:** mediana de 23 chamadas; acima de ~40 ele para e devolve.
Quebre antes de despachar. No plano, cada fatia traz a estimativa de chamadas (arquivos a ler e
a editar, testes, portões); estimativa acima de ~25 → quebre a fatia. Medição de 19–26/10: p90
de 54 chamadas e 22 workers acima de 40.

## Nome do agente

Toda chamada de agente leva no `description` (o rótulo que o responsável vê na lista de agentes)
a fatia ou a tarefa, em português e em poucas palavras, nunca só o tipo do agente. Vale para
todos (`worker`, `explorer`, `Explore`, `researcher`, `spec-writer`, `code-reviewer`, `advisor-opus`, `redator`, `forja`, `revisor-seguranca`):

- `worker`: número e assunto da fatia — "Fatia 2: filtro de competência", "Corrige achados do MR !41".
- `explorer`: a pergunta — "Mapeia upload da planilha", "Onde se calcula o SLA".
- `researcher`: o tema — "Doc do Recharts: legenda".
- `spec-writer` e revisores: o alvo — "Spec 029: carga de OSs", "Revisão do diff da spec 028".
- `Explore`: o alvo — "Acha quem chama calcSla".
- `redator`: o texto — "Aplica respostas na spec 029".
- `forja`: a ação — "Abre o MR da fatia 2".
- `revisor-seguranca`: o alvo — "Segurança do diff do MR !41".

Dois agentes na mesma mensagem nunca têm o mesmo rótulo; o despacho de novo de uma fatia
repete o nome dela com "(2ª)".

## Quantos agentes

Tarefa simples (uma área, uma ou duas fatias): no máximo 3–4 agentes, em geral 1 `explorer` e
1–2 `worker`. Tarefa grande: um agente por frente independente, em paralelo. Não crie agente
para o que uma busca direta num arquivo conhecido responde.

## Sessões

- **Teto de ~300 mil tokens de contexto** (a compactação automática dispara perto de 368 mil e cortava o handoff tarde demais). O hook `auto-handoff.sh` avisa ao passar; termine só
  o passo em curso, grave o handoff (arquivo de estado do projeto) e peça o `/clear`. O arquivo de estado fica curto: ao gravar, apague o que já entrou ou já está anotado em outro lugar (spec, ADR, issue, PR) e deixe só o ponteiro. Ao fechar
  uma tarefa (PR/MR aberto), também. Tarefa nova não começa em sessão que passou do teto.
- **No máximo 2 sessões de desenvolvimento por projeto, divididas por área** (em geral back e
  UI), **mais 1 de ajustes e processo**. O projeto diz no `CLAUDE.md` (ou em `.claude/rules/`)
  que pasta é de qual sessão. Duas sessões nunca editam o mesmo arquivo ao mesmo tempo; tipos e
  contratos compartilhados são do back.
- **Coordenação por arquivo, não por mensagem:** estado, reservas e dependências no arquivo de
  estado do projeto; mensagem só para pedir que a outra sessão pare ou mude o que faz agora.
  Mudança de regra vai para o `CLAUDE.md`/skill.

## Trava por projeto

O hook `~/.claude/hooks/time-de-agentes-edicao.sh` (PreToolUse em `Write|Edit|MultiEdit|NotebookEdit`)
**nega** edição de código pela sessão principal fora dos caminhos de `.claude/time-de-agentes.json`
(`{"opusCodaDireto": ["api/*", ".gitlab-ci.yml", ...]}`; com `*` é glob que atravessa `/`). Só vale
para código; prosa, JSON e YAML passam; subagentes passam sempre. Projeto sem a config: crie a
partir da lista de área sensível e confirme com o responsável. Negou e o arquivo é mesmo seu? O
responsável acrescenta o caminho; nunca contorne pelo shell (`sed -i`, `cat >`).

## Sinais de que você saiu do esquema

- 4º `Read` seguido para entender o código → era do `explorer`.
- 2º `Grep`/`Glob` seguido para achar onde algo está → era do `Explore`. Uma busca só,
  com padrão conhecido, continua sua: abrir um agente custa mais que ela.
- O hook `explorer-haiku.py` negou o brief do `Explore` → o brief pedia explicação (como
  funciona, por quê, fluxo ou regra sem pedir um local) ou citava área sensível: mande ao
  `explorer`; não reescreva o brief só para passar no filtro. Busca ampla, mesmo sem alvo exato,
  passa.
- Mandou ao `Explore` pergunta de "como funciona", regra ou área sensível, ou ele devolveu
  `NEEDS EXPLORER:` e você seguiu com o palpite → é do `explorer`.
- Editando código e rodando teste em loop numa área segura → era do `worker`.
- Aceitou o relatório do worker sem abrir o diff, sem conferir o `--stat` contra o escopo ou
  sem conferir que os testes de aceite seguem iguais aos do brief.
- Brief do worker sem "Não toque" ou sem teto do diff.
- Despachou a primeira fatia de alto risco sem o pre-mortem no plano.
- Mandou ao worker achado de revisor sem `arquivo:linha` e prova, ou suspeita como se fosse achado.
- Vai chamar revisor para spec, doc, fatia isolada ou nova rodada de correção → não existe mais.
- Vai chamar o `code-reviewer` no meio de uma entrega comum ou de uma fatia só → pula; a
  revisão final basta.
- Vai rodar a skill `pr-reviewer` duas vezes no mesmo PR/MR, com o Fable num PR/MR comum, num
  PR/MR sem código, ou passando ao revisor o seu resumo do que foi feito.
- Vai chamar o `advisor` (quando ligado) fora do ponto antes do primeiro brief ao `worker` (para se
  orientar, numa pergunta, spec ou doc, ou no "pronto"), ou o `advisor-opus` numa tarefa que não
  é muito longa.
- Escreveu você mesmo spec de regra, cálculo ou dado → era do `spec-writer`; ou chamou o
  `spec-writer` para spec de tela ou processo → é sua.
- Fez o grilling em texto solto ou várias decisões numa pergunta só.
- O `spec-writer` devolveu pergunta aberta e você respondeu por conta própria → é do responsável.
- Vai chamar o `spec-writer` para aplicar uma resposta que só escolhe entre opções já escritas,
  ou para uma resposta só, com outras ainda por vir → é do `redator` (você confere o diff), ou espere o lote.
- `SendMessage` para dar trabalho novo a um agente que já terminou → abra um agente novo.
- Spec com mais de ~25 KB num arquivo só → quebre antes de levar ao responsável.
- `SendMessage` para completar um brief ou acrescentar escopo a um worker rodando.
- O brief manda ler o PRD, o plano ou a spec inteiros → copie o trecho.
- O brief do worker não traz os testes de aceite.
- Vai chamar um agente com o `description` vazio de sentido ("worker", "explorer", "tarefa")
  → ponha a fatia ou a pergunta (§ Nome do agente).
- O hook negou um merge e você pensa em outro caminho → pare e peça ao responsável.
- Contexto passou de ~300 mil e você vai seguir → handoff e `/clear`.
- Começou a executar sem os critérios de aceite, ou a resposta final não marca cada critério com
  prova.
- Vai abrir PR/MR com ressalva de `DONE_WITH_CONCERNS` que você não conferiu, ou com erro que
  ninguém explicou.
- Despachou o primeiro `worker` sem perguntar por modal se a suíte completa (ou `pnpm check`,
  e2e, testes mobile) pode rodar, ou mandou rodá-la sem "Suíte completa: autorizada" no brief.
- Terminou a etapa pedida e começou a próxima sem o responsável pedir.
