---
id: spec-first
title: "Spec antes do código"
group: core
doc: spec-first
travas: Mudança de comportamento ou de tela começa por spec em docs/specs/NNN-nome.md, aprovada pelo responsável antes de qualquer código | Toda spec traz testes de aceite concretos (dado, ação, resultado exato) e passa pela revisão básica do reviewer-sonnet (modo spec) antes do responsável aprovar | Decisão difícil de desfazer vira ADR em docs/adr/ — nunca decidida em silêncio | Regra de negócio não se presume: dúvida vira pergunta com exemplo concreto e recomendação | Pedido na pressa (sem spec, escopo crescendo, visual sem prancha, "já sobe" sem conferência): parar e apontar o que falta antes de seguir
toggle: core
order: 23
placeholders: []
---

## Spec antes do código

Todo projeto trabalha em **SDD + TDD**: a spec define o comportamento, os testes saem dos critérios da spec (vermelho antes do verde), e o PR confere a spec item a item. O processo, o modelo de spec e o modelo de ADR moram em `docs/specs/README.md` e `docs/adr/README.md` — este módulo é o contrato; aqueles dois arquivos são o passo a passo.

### Quando há spec

Toda mudança de **comportamento** ou de **tela** começa por uma spec curta em `docs/specs/NNN-nome.md`, **aprovada pelo responsável antes de qualquer código**. A spec traz: pedido literal, problema, critérios Given/When/Then, testes de aceite, fora do escopo e perguntas abertas.

Dispensa: correção trivial (texto, typo, lint) e protótipo descartável para prancha, que nunca vai para a branch principal. Spec que muda no caminho volta para "rascunho" e é reaprovada — nunca alterada em silêncio.

Mudança visual também precisa de **prancha aprovada** (opções e capturas reais) antes do código; a revisão visual da tela contra a prancha é da sessão principal.

### Testes de aceite

Toda spec tem uma seção **Testes de aceite**: para cada critério, um ou mais casos concretos com o **dado de entrada exato** (valores, não "um registro qualquer"), a ação, o **resultado esperado exato** (número, texto, estado da tela) e o tipo de teste com o arquivo provável. Inclui casos de borda (vazio, duplicado, limite, dado antigo, erro) e pelo menos um caso que deve ser rejeitado. Quando a regra calcula ou conta, mostra a conta passo a passo.

Esses casos vão no brief do `worker`, que os transforma em testes que **falham antes do código** — o vermelho observado de cada um entra nas evidências do PR.

### Revisão básica antes do responsável

Toda spec, de quem quer que a escreva, passa pelo `reviewer-sonnet` (agente global, Sonnet, effort medium) em **modo spec** (pelo `reviewer-opus` quando a spec fixa cálculo ou regra de dado delicada) antes de ser mostrada ao responsável. Ele procura critério ambíguo, borda faltando, teste de aceite sem dado concreto, conta errada, contradição com ADR ou spec existente e regra presumida. Veredito: pronta para o responsável, pronta com ajustes, ou volta para o `spec-writer`. Depois a spec vai ao responsável, que dá a **palavra final**.

### ADR para decisão difícil de desfazer

Decisão de arquitetura ou de processo que é difícil de desfazer (banco, hospedagem, autenticação, fluxo de Git, modelo de dados) ou que direciona várias partes do código vira ADR em `docs/adr/NNNN-titulo.md` (modelo e índice em `docs/adr/README.md`). Decisão de uma tela só ou regra isolada fica na spec. ADR aceito não se reescreve: decisão que mudou gera ADR novo e marca o antigo como substituído. Antes de mudar algo que um ADR cobre, ler o ADR.

### Quem escreve

| Spec ou ADR | Quem escreve |
|---|---|
| **Só** regra de negócio, cálculo, contagem ou classificação de dado, e modelo de dados (spec ou ADR) | `spec-writer` (agente global, Fable, recurso escasso), a partir do brief com as respostas do grilling |
| Todo o resto: fluxo de tela, UI e usabilidade (texto, rótulo, ordem, espaçamento, estado vazio, atalho, foco), processo, arquitetura e escolha de lib sem regra de dado | a sessão principal, depois de grilling por modal |

Na dúvida entre os dois, o critério é o risco: se errar custa regra de negócio, cálculo ou dado, é do `spec-writer`; senão, da sessão principal (o Fable é escasso). Spec da sessão principal que cresce e passa a tocar regra, cálculo ou dado volta para o `spec-writer`. **Quem escreve a spec não implementa o que ela pede.**

**Grilling é sempre da sessão principal, por modal** (subagente não fala com o responsável): uma decisão por pergunta, com exemplo concreto e a recomendação como primeira opção, percorrendo cada ramo até não sobrar decisão presumida. As perguntas abertas que o `spec-writer` devolver voltam ao responsável por modal; a resposta nunca é presumida pela sessão.

### Antes do grilling: entender o terreno e propor caminhos

No molde do *brainstorming*: antes de perguntar, a sessão principal vê o contexto (arquivos, docs, commits recentes, issues), avalia o tamanho do pedido (pedido com subsistemas independentes vira sub-projetos, cada um com spec, plano e implementação próprios) e, quando houver mais de um caminho, mostra 2 ou 3 abordagens com prós e contras e a recomendação dela antes de fechar o desenho. Nada de código antes do desenho aprovado, por menor que pareça.

### Sincronia local × remoto, antes da spec e do plano

Antes de escrever a spec, de escrever o plano e de mostrar qualquer um ao responsável: `git fetch origin` e, para cada doc que vai ser tocado (spec, plano, PRD, ADR, README, `CLAUDE.md`), comparar com a base remota (`git log HEAD..origin/<base> -- <doc>` e `git diff HEAD origin/<base> -- <doc>`) e com as outras worktrees e branches abertas (`git worktree list`; PR com a mesma pasta em mudança). Compare também as issues da forja ({{#github}}`gh issue list`{{/github}}{{#gitlab}}`glab issue list`{{/gitlab}}) com o que a spec e o plano citam: número, título, estado e forja certos. Remoto à frente ou outra branch mexendo no mesmo doc → alinhar antes (rebase, ou combinar com a outra sessão); divergência de issue → corrigir a referência ou avisar o responsável. O resultado vai no brief do `spec-writer`, que não tem shell.

### Autorrevisão antes do revisor

Quem escreveu a spec confere, na hora e sem subagente: nenhum placeholder (TBD, "tratar erros adequadamente", "igual ao item N"), consistência interna, escopo do pedido literal, e cada ambiguidade resolvida numa leitura explícita. Só então vai para a revisão básica do `reviewer-sonnet` (o `reviewer-opus` se a spec fixa cálculo ou regra de dado delicada).

### Plano depois da spec aprovada

Com a spec aprovada e a sincronia refeita, o plano sai no molde do *writing-plans*: restrições globais copiadas da spec; uma tarefa por fatia, com os arquivos (criar/editar, com linhas), os contratos de entrada e saída e os passos de TDD (teste que falha, rodar e ver falhar, código mínimo, rodar e ver passar, commit); sem placeholder. Plano grande e difícil de desfazer, ou médio com risco, passa pelo `advisor-opus` antes de liberar.

### Regra de negócio não se presume

Na dúvida sobre como algo deve contar, aparecer ou se comportar, **pergunta-se**, com um exemplo concreto e a recomendação. Se for preciso estender uma regra a um caso que ela não cobria, isso é dito explicitamente para o responsável confirmar. A spec registra o que ficou decidido e marca como pendente o que ainda é pergunta aberta.

### Critérios de aceite na primeira mensagem

Toda tarefa (não pergunta simples) abre com **critérios de aceite**: checklist binário em que cada item diz como será verificado (comando, teste, observação de UI); Given/When/Then para regra de negócio. Diz também o que fica **fora do escopo**. Os critérios vão no brief do worker ("Pronto quando"). Critério que muda no caminho é avisado, não trocado em silêncio.

### Segurar o responsável quando vem na pressa

A sessão principal segura o responsável quando ele vai com pressa: pedido de código sem spec, escopo crescendo no meio da tarefa, mudança visual sem prancha aprovada, regra de negócio presumida, "já sobe" sem conferência. Para, diz em uma frase o que falta e propõe o passo (spec, prancha, pergunta) antes de seguir.
