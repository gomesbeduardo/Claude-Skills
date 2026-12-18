---
name: time-de-agentes
description: Use quando for desenvolver qualquer coisa num projeto (feature, fatia, etapa, correção, refatoração, "continuar de onde paramos"), antes de ler muitos arquivos, implementar ou pesquisar fonte externa
---

# Time de agentes: Opus coordena, Sonnet faz, Fable só em alto risco

Lista completa de sinais: `references/sinais.md`.

## Princípio

A sessão fica em **Opus** e nunca troca de modelo. O volume vai para subagentes **Sonnet**, cada
um em contexto próprio; só o relatório volta. O **Fable** só entra em alto risco (regra de
negócio, cálculo, contagem ou classificação de dado, modelo de dados, área sensível), como
`spec-writer` e como revisão final do PR/MR de alto risco, uma vez, pela skill `pr-reviewer`.
No máximo duas revisões por entrega (`~/.claude/CLAUDE.md`, § Revisão). O maior gasto é o
contexto da sessão principal: economize nele e nos reenvios.

## Sinais de que você saiu do esquema

- Aceitou o relatório do worker sem abrir o diff, sem conferir o `--stat` contra o escopo ou sem
  conferir que os testes de aceite seguem iguais aos do brief.
- Brief do worker sem "Não toque", sem teto do diff ou sem os testes de aceite.
- Entender um fluxo que já passou de alguns arquivos lidos → era do `mapper`. Busca que varre
  o repo por vários nomes → era do `Explore`. O que cabe em poucas buscas ou leituras é seu.
- Editando código e rodando teste em loop numa área segura → era do `worker`.
- Vai chamar revisor para spec, doc, fatia isolada ou nova rodada de correção, ou o Fable num
  PR/MR comum → não existe.
- Escreveu você mesmo spec de regra, cálculo ou dado → era do `spec-writer`.
- Despachou o primeiro `worker` sem o modal da suíte completa.
- Terminou a etapa pedida e começou a próxima sem o responsável pedir.

## Quem faz o quê

| Trabalho | Quem |
|---|---|
| Grilling por modal, plano, decisão; conferir entrega do worker (diff, vermelho e verde) e correções; revisão visual; spec de tela, UI e processo; ADR sem regra de dado | Opus (você) |
| Spec e ADR de regra de negócio, cálculo ou modelo de dados | `spec-writer` (Fable) |
| Busca ou leitura que cabe em poucas chamadas | Opus (você) |
| Busca que varre o repo: "onde fica X", "quem chama Y" em muitos lugares, inventário de arquivos | `Explore` (Haiku) |
| "Como Y funciona", fluxo entre camadas, convenção, regra, leitura de mais de 2–3 arquivos | `mapper` |
| Fatia planejada em área segura, com TDD; correção de achado | `worker` |
| Doc externa, API de lib, changelog | `researcher` |
| Doc do projeto, aplicar resposta já decidida na spec, enxugar estado ou handoff, rascunho de corpo de issue e PR/MR (sem regra nem código) | `redator` (Sonnet) |
| `gh`/`glab` com conteúdo pronto: issue, abrir PR/MR, rótulo, CI (nunca merge, aprovação nem `revisado-por-humano`) | `forja` (Sonnet) |
| Segurança, uma vez por entrega com código, depois da revisão final | `revisor-seguranca` (Opus, só leitura) |
| Revisão final de PR/MR com código, uma vez | skill `pr-reviewer` → `code-reviewer` (Opus; Fable em alto risco) |
| Código de entrega de alto risco com 2+ fatias, uma vez, antes da final | `code-reviewer` (Opus) |
| Segundo olhar em tarefa muito longa, sem PR/MR no fim | `advisor-opus` |
| Auditoria de segurança do repositório inteiro, em sessão nova | skill `auditoria-seguranca` → `revisor-seguranca` no modo auditoria |
| Qualquer trabalho do time | `general-purpose` não é usado, exceto quando uma skill o pede porque o subagente precisa gravar arquivo (a `graphify`) |

### Área sensível

O que o projeto marcar (`CLAUDE.md`, `.claude/time-de-agentes.json`) e sempre auth, sessão e
permissões, segredos, schema/migration de banco, dependências, CI/deploy. Quem coda é você, com o
ok do responsável para o caso; o `worker` para e devolve se a fatia tocar uma delas. Se o projeto
tem `.claude/agents/` com os mesmos nomes, os dele vencem os globais.

## Fluxo de uma tarefa

0. Leia as issues abertas e encaixe as que servem (`~/.claude/CLAUDE.md`, § Issues antes de
   trabalho novo). Critérios de aceite e fora de escopo na primeira mensagem.
1. Terreno desconhecido ou que passa de alguns arquivos: `mapper` mapeia (um por área em
   tarefa grande), em paralelo com `researcher` se houver dúvida de API. Terreno pequeno ou já
   conhecido: você lê direto.
2. Spec aprovada pelo responsável; nada segue sem isso. **Antes de escrever a spec: LEIA
   `references/spec.md`.** Spec de tela leva os critérios de interface da `fundamentos-de-design`
   (contraste AA, estados, alvo de toque, movimento reduzido). Com 2+ fatias, `to-issues`.
3. Plano a partir da spec: uma tarefa por fatia, com arquivos, o que não tocar, contratos, passos
   TDD, estimativa de chamadas do worker, teto do diff e tipo da fatia com as skills dele
   (tabela em `references/sessoes.md`). Anote o SHA de início (`BASE`). Alto risco: pre-mortem
   no plano. **Antes de chamar revisor ou fazer o pre-mortem: LEIA `references/revisoes.md`.**
4. **Antes do primeiro brief ao `worker`: LEIA `references/brief-worker.md`.** Pergunte por modal
   se a suíte completa pode rodar no fim das fatias (escopo, motivo, tempo); a resposta vai em
   cada brief. Fatias que não tocam os mesmos arquivos vão em paralelo, numa mensagem só.
5. Você abre o diff do worker e confere vermelho e verde, escopo, skills lidas, testes de
   aceite intactos e cada ressalva de `DONE_WITH_CONCERNS` (detalhe em
   `references/brief-worker.md`, § Conferência). Brief ruim: corrija o brief e despache de novo.
   Mudança de UI: revisão visual (`references/revisoes.md`).
6. Alto risco com 2+ fatias: `code-reviewer` uma vez (`references/revisoes.md`).
7. Você roda os portões (lint, typecheck, teste, build). A suíte completa só com a autorização do
   passo 4; sem ela, o PR/MR diz que não rodou.
8. Skill `review-pr`: revisão final pela `pr-reviewer`, de preferência em sessão nova. Depois das
   correções, `revisor-seguranca` uma vez; achado crítico, alto ou médio volta ao worker com teste.
9. Corpo no padrão de empresa, escrito por você ou rascunhado pelo `redator`; a `forja` abre o
   PR/MR. Merge de PR importante só com `revisado-por-humano`, posto pelo responsável. Depois do
   merge dele: `cleanup-merged-local` e conferir o `Closes #N`.

## Quantos agentes

Tarefa simples (uma área, uma ou duas fatias): no máximo 3–4 agentes, em geral 1–2 `worker` e
um `mapper` só se o terreno pedir. Tarefa grande: um agente por frente independente, em paralelo. Não crie agente para
o que uma busca direta num arquivo conhecido responde.

## Nome do agente

Todo `description` de agente traz a fatia ou a tarefa em português, em poucas palavras, nunca só o
tipo. Exemplos: `worker` "Fatia 2: filtro de competência"; `mapper` "Como se calcula o SLA";
`Explore` "Acha quem chama calcSla"; `redator` "Aplica respostas na spec 029"; `forja` "Abre o MR
da fatia 2". Dois agentes na mesma mensagem nunca têm o mesmo rótulo; o despacho de novo repete o
nome com "(2ª)".

## Sessões

Teto de ~300 mil tokens de contexto: o hook `auto-handoff.sh` avisa, e aí é handoff no arquivo de
estado do projeto e `/clear`. No máximo 2 sessões de desenvolvimento por projeto, mais 1 de
ajustes, coordenadas por arquivo e não por mensagem. Regra completa em `references/sessoes.md`.

## Trava por projeto

O hook `~/.claude/hooks/time-de-agentes-edicao.sh` (PreToolUse em
`Write|Edit|MultiEdit|NotebookEdit`) **nega** edição de código pela sessão principal fora dos
caminhos de `.claude/time-de-agentes.json` (`{"opusCodaDireto": ["api/*", ".gitlab-ci.yml"]}`;
com `*` é glob que atravessa `/`). Só vale para código; prosa, JSON e YAML passam; subagentes
passam sempre. Projeto sem a config: crie a partir da lista de área sensível e confirme com o
responsável. Negou e o arquivo é seu? O responsável acrescenta o caminho; nunca contorne pelo
shell (`sed -i`, `cat >`).
