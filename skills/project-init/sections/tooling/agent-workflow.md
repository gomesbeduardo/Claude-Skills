---
id: agent-workflow
title: "Workflow de agentes"
group: tooling
doc: agent-workflow
toggle: agent-tooling
order: 70
placeholders: []
artefatos: time-de-agentes.json, pr-review.json
travas: Um agente, uma função: quem escreve a spec não implementa, quem implementa não revisa o próprio trabalho | Fatia que toca regra, dado ou área sensível passa pelo revisor do caminho conforme o risco (reviewer-opus em área sensível e regra; reviewer-sonnet no resto), e o diff consolidado tem uma revisão final antes de abrir o PR: pr-reviewer (Fable) em alto risco, reviewer-opus no resto | PR importante só faz merge com o rótulo revisado-por-humano, posto pelo responsável depois do último commit — nenhum agente põe esse rótulo
---

## Workflow de agentes

Três arquivos cobrem o contrato entre humano e agente:

- **CLAUDE.md** — quickref + travas absolutas. Top of mind do agente: o que nunca fazer, o que sempre fazer, ponteiros pras skills/agents/commands.
- **AGENTS.md** — índice da doc canônica; o detalhe mora em arquivos por tópico sob `docs/agents/` (arquitetura, testes, UI, workflow…), cada um carregado só quando a tarefa precisa dele. Consultar o arquivo apontado quando CLAUDE.md não cobre o caso.
- **LESSONS.md** — cronológico, mais recente no topo. Registro de erros e regras aprendidas durante o desenvolvimento. Cada entrada tem data, contexto e regra a aplicar.

Toda decisão de processo aprendida na prática é registrada em `LESSONS.md`. Quando virar regra permanente, sobe pra `CLAUDE.md` (trava) ou `AGENTS.md` (detalhe).

### Quem coda o quê — a trava

A sessão principal planeja, revisa e coda **só** as áreas sensíveis; o resto é fatia de subagente (`worker`), conforme a skill global `time-de-agentes`. Regra em `.md` perde peso no meio de uma sessão longa, então a divisão é imposta: o hook global `~/.claude/hooks/time-de-agentes-edicao.sh` **nega** edição de código pela sessão principal fora dos caminhos listados em `.claude/time-de-agentes.json` → `opusCodaDireto`. Subagentes passam sempre.

A lista espelha a seção de área sensível deste `AGENTS.md` (auth, segredos, banco/migrations, dependências, CI/deploy e o que o produto tiver de crítico). Mudou uma, muda a outra. Padrões relativos à raiz: sem `*` é literal; com `*` é glob que atravessa `/`.

### Papéis dos modelos

A sessão principal fica em **Opus** e não troca de modelo no meio do trabalho (trocar relê o cache inteiro). O volume (leitura, loop de teste, pesquisa) vai para subagentes **Sonnet** em contexto próprio; só o relatório volta. **Fable é o recurso mais escasso (o limite semanal não aguenta uso frequente): só em alto risco**, em três papéis, e **nunca** coda nem edita arquivo de código:

| Papel do Fable | O que faz |
|---|---|
| `advisor` | **obrigatório só antes de declarar pronta uma tarefa longa de alto risco que não termina em PR com revisão final** (quando termina, a revisão final é a garantia de qualidade da entrega). Plano grande, o mesmo erro pela 3ª vez e o "pronto" de tarefa longa de risco comum sem PR são do `advisor-opus`. Nunca por conta própria: cada chamada relê a conversa inteira |
| `spec-writer` | escreve **só** a spec e o ADR de regra de negócio, cálculo ou modelo de dados. O resto (fluxo de tela, UI, processo, arquitetura sem regra de dado) a sessão principal escreve — ver `docs/agents/spec-first.md` |
| `pr-reviewer` | a revisão **final** do PR, **uma vez**, sobre o diff consolidado, **só em PR de alto risco** (área sensível, regra de negócio, cálculo ou dado, portão de PR) — ver § Review agents. Quando aprova, a sessão principal põe o selo (rótulo) `revisado-por-fable`. PR de risco comum tem a revisão final do `reviewer-opus` (selo `revisado-por-opus`); PR só de doc comum dispensa |

Fable só nesses três papéis e só em alto risco, por economia de tokens. As demais revisões são do `reviewer-sonnet` e do `reviewer-opus` (abaixo), divididas por risco.

Os demais agentes:

| Agente | Modelo | Para quê |
|---|---|---|
| `reviewer-sonnet` | Sonnet, effort medium, só leitura | revisões do caminho de risco comum, com a mesma postura de QA e dev sênior implacável: revisão básica de spec (modo spec), docs, fatia de `worker` que não toca área sensível nem regra de negócio, e a nova revisão de rodada de correção pequena |
| `reviewer-opus` | Opus, effort high, só leitura | revisões de alto risco do caminho, com a mesma postura: código de área sensível (inclusive o que a sessão principal escreveu), regra de negócio, cálculo ou contagem de dado, o portão de PR, a conferência de números quando a mudança mexe em cálculo, contagem ou classificação, e a **revisão final do PR de risco comum** (uma vez; veredito `PR reviewer (Opus)`). Rodada de correção que só mexe em texto a sessão principal confere por `grep`, sem revisor. Fatia trivial ela confere pelo diff. Um revisor por frente, nunca dois na mesma coisa |
| `advisor-opus` | Opus, effort xhigh, só leitura | revisão de plano (grande ou médio com risco), desempate entre abordagens, o mesmo erro pela 3ª vez e o "pronto" de tarefa longa de risco comum sem PR. Não vê a conversa: brief completo. Revisão de código **não** é dele, é do `reviewer-sonnet` ou do `reviewer-opus`, pelo risco |
| `mapper` | Sonnet, só leitura | mapeia arquivos, camadas e padrões; leitura de mais de 2–3 arquivos |
| `worker` | Sonnet | implementa uma fatia já planejada, em área segura, com TDD, e devolve o vermelho e o verde observados |
| `researcher` | Sonnet, só leitura | doc externa e API de lib, em fonte primária |

`spec-writer`, `pr-reviewer`, `reviewer-sonnet`, `reviewer-opus` e `advisor-opus` são **globais** (`~/.claude/agents/`): o projeto os referencia, não os copia. Se o projeto criar um agente local de mesmo nome em `.claude/agents/`, o do projeto vence.

**Número de agentes**: o que a tarefa pede, não o mínimo. Tarefa simples: no máximo 3–4 (em geral 1–2 `worker` e um `mapper` só se o terreno pedir). Tarefa média ou grande: um agente por frente independente, em paralelo numa mensagem só (um `mapper` por área, `researcher` se houver dúvida de API, um `worker` por fatia que não toca os mesmos arquivos) e uma revisão final, uma vez, do diff consolidado: `pr-reviewer` (Fable) em alto risco, `reviewer-opus` no resto. Mais agentes não compensa brief ruim: cada um recebe o brief completo, com o caminho absoluto da worktree, na primeira vez.

### Um agente, uma função

Ninguém mantém sempre a mesma visão, e quem a mantém fica cego para mudança e falha. Por isso cada agente faz uma única coisa: quem escreve a spec não escreve o código; quem faz a UI não mexe no backend nem no banco; quem implementa não revisa o próprio trabalho. Vale para tudo: spec, UI, backend, banco, testes, revisão, docs. Ajuste pequeno pode ser feito por qualquer agente **desde que na área em que ele já atua**. Fora da própria área, mesmo pequeno, vai para o agente responsável; se não houver agente para aquela área, a sessão principal avisa o responsável e pergunta se pode ser feito nela. Isso inclui a própria sessão principal: ela coordena e decide, e só codifica com o ok explícito do responsável para aquele caso (e nas áreas liberadas em `.claude/time-de-agentes.json`).

### Hooks globais

Os hooks são **globais**, em `~/.claude/hooks/` (fonte única, nada é copiado para o projeto, que depende deles). Num projeto sem eles, o fluxo vira só convenção em `.md`, que perde peso no meio de uma sessão longa — instale-os por máquina.

| Hook | Quando roda | O que faz |
|---|---|---|
| `time-de-agentes.sh` | a cada mensagem do responsável (UserPromptSubmit) | em pedido de desenvolvimento, lembra a sessão principal de seguir a skill `time-de-agentes` (delegar leitura, fatia e pesquisa; spec antes do código; `reviewer-opus` e `pr-reviewer`; PR no padrão) |
| `time-de-agentes-edicao.sh` | antes de cada edição de arquivo (PreToolUse) | nega edição de código pela sessão principal fora dos caminhos de `.claude/time-de-agentes.json`; subagentes passam |
| `pr-revisao.sh` | antes de {{#github}}`gh pr create` / `gh pr merge`{{/github}}{{#gitlab}}`glab mr create` / `glab mr merge`{{/gitlab}} e de `git push` (PreToolUse em Bash) | nega abrir o PR sem as seções do padrão e sem a linha `- PR reviewer (Fable): **<veredito>**` (ou `(Opus)`) (`bloqueado` só como rascunho; `dispensado` só em PR de baixo risco); nega o merge de PR importante sem o rótulo `revisado-por-humano` posto depois do último commit, e o merge automático de PR importante; nega pôr esse rótulo{{#gitlab}}, `glab mr approve`{{/gitlab}} e merge, aprovação ou rótulo pela API; nega `git push` direto em branch protegida (`main`, `master`, `staging`) e em branch cujo PR já tem o rótulo (a revisão ficaria velha) |

`.claude/pr-review.json` (já escrito pelo init) guarda as listas que o `pr-revisao.sh` usa para decidir o que é **PR importante**: `baixoRisco` (doc comum, imagens) e `sempreImportante` (regra, spec, ADR, docs do agente, `.claude/*`, `.github/*`, `.gitlab/*`, `.gitlab-ci.yml`) e `branchesProtegidas` (onde o push direto é negado; a branch base deste projeto entra com `main` e `master`). Os valores vêm do padrão do hook; ajuste-os ao projeto se preciso. Padrões relativos à raiz do repo; `*` atravessa `/`.

### Revisão humana — o rótulo `revisado-por-humano`

PR **importante** é o que vai para a branch de produção ou toca qualquer arquivo que não seja de baixo risco (código, regra, spec, ADR, deploy, banco, API). Ele só faz merge com o rótulo `revisado-por-humano`, que **só o responsável coloca**, pelo {{#github}}GitHub{{/github}}{{#gitlab}}GitLab{{/gitlab}}, **depois do último commit** do PR — commit novo depois do rótulo invalida a revisão e exige recolocar (o hook até nega o push numa branch cujo PR já tem o rótulo). Nenhum agente põe o rótulo, nem contorna o hook (API, push direto, criar o rótulo{{#gitlab}}, aprovar o MR com `glab mr approve`{{/gitlab}}); se o hook negou, o passo é pedir a revisão ao responsável.

Os **selos por revisor** são outra coisa: marcam *quem* revisou, são postos pela sessão principal depois de abrir o PR e **nenhum libera merge**. `revisado-por-fable`: o `pr-reviewer` (Fable) aprovou o diff consolidado (ou aprovou com ajustes e todo achado crítico, alto e médio fechou no loop; baixo não bloqueia). `revisado-por-opus` e `revisado-por-sonnet`: as revisões do `reviewer-opus` ou do `reviewer-sonnet` (fatias e rodadas de correção) fecharam sem achado crítico, alto ou médio aberto; `revisado-por-opus` é também o selo da revisão final de PR de risco comum. `revisado-por-codex`: só existe quando o revisor adversário de outro fornecedor estiver ligado (hoje desligado). Os rótulos de selo nascem no `SETUP-CHECKLIST.md`; `revisado-por-humano` é criado e posto só pelo responsável.

### Fluxo de uma tarefa

0. **Critérios de aceite** (checklist binário, com como verificar) e fora de escopo, na primeira mensagem.
1. Terreno desconhecido ou que passa de alguns arquivos: `mapper` mapeia (um por área em tarefa média ou grande), em paralelo com `researcher` se houver dúvida de API. Terreno pequeno a sessão principal lê direto.
2. **Spec** (e ADR, se houver decisão de arquitetura): entender o contexto e propor 2 ou 3 caminhos, **sincronia local × remoto** (docs e issues), grilling por modal, escrita pelo `spec-writer` (só regra de negócio, cálculo ou modelo de dados) ou pela sessão principal (o resto), autorrevisão, revisão básica do `reviewer-sonnet` (modo spec; `reviewer-opus` se a spec fixa cálculo ou regra de dado delicada) e aprovação do responsável. Detalhe em `docs/agents/spec-first.md`.
3. **Plano**, refazendo a sincronia local × remoto: uma tarefa por fatia, com arquivos, contratos e passos de TDD, sem placeholder. Plano grande e difícil de desfazer, ou médio com risco, passa pelo `advisor-opus`.
4. Fatia em área segura vai para o `worker` com o brief abaixo; fatias independentes, em paralelo.
5. A sessão principal abre o `git diff` do worker e confere o vermelho e o verde que ele trouxe. Brief ruim gera relatório ruim: corrige o brief, não remenda o código à mão. Mudança de UI: revisão visual dela.
6. **Revisão da fatia e loop de correção.** O revisor do caminho, pelo risco: `reviewer-opus` na fatia que toca área sensível, regra de negócio ou cálculo (inclusive o que a sessão principal codou); `reviewer-sonnet` na fatia comum. Achado **crítico, alto ou médio** entra no loop (§ Gravidade e loop de correção, em Review agents, e o comando `/review-pr` § 4): quem implementou corrige a lista inteira, um teste por achado, suíte inteira de novo; o revisor do caminho daquela área revisa só `BASE..HEAD` (rodada que só mexe em texto, a sessão principal confere por `grep`); no máximo 3 voltas; para e leva ao responsável quando o mesmo achado volta, a correção exige decisão de regra de negócio, as voltas acabam ou há discordância com prova. Baixo vira recomendação. Antes de corrigir, confere-se no código se o achado é real.
7. Portões finais (lint, typecheck, teste, build) rodados pela sessão principal. A garantia de qualidade da entrega é a revisão final do passo 8; tarefa longa sem PR fecha com o `advisor` (Fable) se for de alto risco, ou com o `advisor-opus` se for de risco comum.
8. **PR** no padrão, `/review-pr`: revisão final uma vez no diff consolidado (`pr-reviewer` em alto risco, `reviewer-opus` no resto), selos por revisor, depois dos selos, comentário no PR com as Mudanças na forja (branch, PR, rótulo, proteção, variável; uma linha cada, com o link) e a mesma lista no relatório ao responsável.

### Brief para subagente

**Briefs em inglês**, para todo subagente (worker, mapper, researcher, revisores, spec-writer, advisor-opus): gasta menos token, e o relatório volta em inglês. O que vai ao responsável, ao PR e aos docs do projeto (spec, ADR, PRD) continua em português. O SHA de início (`BASE`) é anotado antes de despachar. O brief traz, nesta ordem: **Where** (caminho absoluto da worktree, todo `arquivo:linha` já nesse caminho), **Goal** (o comportamento da fatia numa frase), **Files** (os que pode criar ou editar, com contratos e `arquivo:linha`), **Constraints** (as travas que a fatia pode violar), **Acceptance tests** (os casos da spec copiados como estão; ele escreve esses testes primeiro e mostra o vermelho), **Done when** (testes que devem existir e passar, e os comandos de verificação), **Return** (status, arquivos tocados, vermelho e verde observados, comandos rodados, dúvidas) e **Commit** (sim ou não; padrão não, e se sim o trailer exato).

O `worker` devolve um destes status: `DONE`, `DONE_WITH_CONCERNS` (terminou, com ressalva que a sessão principal precisa pesar), `NEEDS_CONTEXT` (faltou informação que o brief não trazia) ou `BLOCKED` (não consegue seguir). `BLOCKED` pede mais contexto, fatia menor ou decisão do responsável; nunca "tente de novo igual". Brief completo na primeira vez: `SendMessage` serve para responder dúvida que o subagente levantou, não para completar brief que saiu pela metade.

### Padrão de PR

O corpo do PR segue `.github/pull_request_template.md` (já escrito pelo init), com as seções `## Contexto`, `## O que mudou`, `## Como testar`, `## Evidências`, `## Riscos e rollback`, `## Fora do escopo`, `## Revisão` (a linha `- PR reviewer (Fable): **<veredito>**`, ou `(Opus)` quando a revisão final foi do `reviewer-opus`, com UM valor em negrito: aprovado, aprovado com ajustes, bloqueado ou dispensado; mais o resumo, a tabela de achados por gravidade crítico/alto/médio/baixo, as recomendações e o loop), e `## Checklist`. Escrito para quem não acompanhou o trabalho. Atribuição: o commit termina com o trailer `Co-Authored-By: Claude <noreply@anthropic.com>` e o corpo do PR termina com a linha "Desenvolvido com apoio do Claude Code."; nunca `Claude-Session:`, link de sessão nem "Generated with Claude Code" (vale também para o brief de worker). Demais regras de commit e branch: módulo Git workflow (`docs/agents/git-workflow.md`, com o toggle `ci-cd`).
