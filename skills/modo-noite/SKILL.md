---
name: modo-noite
description: 'Subcomandos preparar, executar N, ajustar N e publicar N. Roda tarefas da fila sem supervisão, de noite, uma sessão nova por tarefa, anotando em docs/noite.md o que depende do responsável. Use quando o responsável pedir "modo noite", "/modo-noite preparar", "monta a fila da noite", "vou dormir, roda isso", ou quando o orquestrador abrir a sessão com um dos subcomandos.'
argument-hint: "preparar | executar #N | ajustar #N | publicar #N"
---

# Modo noite

O orquestrador `noite.py` abre uma sessão `claude -p` nova por tarefa da fila (Sonnet, teto de US$ 10 por sessão), confere pelo `verificar` e anota em `docs/noite.md` o que depende do responsável. Critérios: `SPEC.md` e `SPEC-002` a `SPEC-004`, nesta pasta.

Fora do git: `docs/noite-fila.json` (fila e autorizações; só o `noite.py` muda o `status`), `docs/noite.md` (relatório e pendências) e `.noite/` (handoffs, resumos, lock, e em `noites/<id>/` logs, temporários e o `settings.json` da noite).

## `preparar` (de dia, com o responsável)

Leia `PREPARAR.md`, nesta pasta, e siga-o. A sessão da noite não lê esse arquivo.

## `executar #N` (sessão da noite, ninguém olhando)

O orquestrador passa `NOITE_REPO`, `NOITE_MD`, `NOITE_FILA`, `NOITE_DIR`, `NOITE_TMP`, `NOITE_ISSUE`, `NOITE_WORKTREE` e `NOITE_HANDOFF`. A sessão roda na worktree da noite, na branch da tarefa, sem MCP. Imagem ou arquivo acima de 40 KB só com `offset` e `limit`: leitura grande vai para um subagente.

1. **Orientação, nesta ordem, antes de qualquer mudança:**
   1. `.noite/resumo-<N>.md` (em `$NOITE_DIR`) e `$NOITE_HANDOFF`, se existirem. Com o resumo, não releia issue nem spec inteiras: volte à spec só pelos trechos que ele cita (arquivo e linha). Pule os itens 2 a 4;
   2. a issue #N (`gh issue view N --json title,body,comments --jq '.title, .body, (.comments[]|.body)'`, sozinho na linha);
   3. a spec da tarefa, só as seções que a issue cita;
   4. `contexto` e a entrada da tarefa em `$NOITE_FILA`, sem ler a fila inteira: `jq --argjson n "$NOITE_ISSUE" '{contexto, tarefa: (.tarefas[] | select(.issue == $n))}' "$NOITE_FILA"`;
   5. a seção da tarefa em `$NOITE_MD`;
   6. `git log --oneline -20`.

   **Resumo da tarefa.** Sem resumo, esta é a 1ª sessão: depois dos itens 2 a 4, grave `.noite/resumo-<N>.md` com os critérios de aceite e o ID de cada teste, os trechos da spec que valem (citados, com arquivo e linha), os arquivos que a fatia toca e as decisões das `respostas`. Antes de trabalho novo, rode só os testes de aceite já escritos (os IDs do resumo) para ver o que ficou quebrado; sem resumo, os testes que já passavam.
2. **Carregue a skill `time-de-agentes` (ferramenta Skill) antes de qualquer trabalho e siga-a como de dia.** Critérios primeiro, `explorer` para leitura ampla, `researcher` para doc externa, código só pelo `worker` (TDD, brief em inglês), o `spec-writer` não roda à noite (sem Fable): spec de regra, cálculo ou dado vira pendência; a de tela ou processo é sua (skill `write-spec`). O brief do `worker` traz o caminho e o intervalo de linhas de cada arquivo que ele vai mexer (do resumo ou do `explorer`). A noite troca três coisas:
   - pergunta por modal (`AskUserQuestion`) vira pendência no `$NOITE_MD`;
   - aprovação do responsável não existe: a spec chega aprovada pela fila, e o que pediria aprovação nova vira pendência;
   - revisão final, revisão de segurança e PR não são desta sessão: o orquestrador abre `/pr-reviewer` e `publicar`, e o `publicar` chama o `revisor-seguranca` e o `forja`.
3. **Contexto curto.** Leitura grande de spec, diff e screenshot vai ao `explorer` ou ao `worker`; do diff do worker, `git diff --stat` e só os trechos que importam. Temporário e saída longa vão para `$NOITE_TMP`, e só o fim entra na conversa: `comando > "$NOITE_TMP/x.log" 2>&1; tail -20 "$NOITE_TMP/x.log"`. Use `grep`, não releia arquivo grande, não recapitule.
4. **A noite nunca espera nem pergunta.** Dúvida de regra, escolha que a spec não cobre ou ação recusada pelo classificador ou por hook vira pendência em `$NOITE_MD`, em `## Pendências (responda no campo Resposta)`, com o próximo número livre, e a sessão segue no que não depende dela. Termina `bloqueada` só quando nada mais anda sem a resposta.
   ```
   ### P<n> · #N · <título curto>
   Pergunta: <a decisão, em uma frase>
   Exemplo: <caso concreto com valores>
   Recomendação: <o que você faria e por quê>
   Parado: <o que fica sem fazer até a resposta>

   **Resposta:** 

   ---
   ```
   O formato é lido por script e falha fechado: título exato `### P<n> · #<issue> · <título>` (ponto médio `·`), linha em branco antes e depois de `**Resposta:**` (campo vazio, sempre o último), fecha com `---`. Não apague nem reescreva pendência existente.

   **Teste reduzido é dívida com dono.** Se um teste de aceite roda só em parte (outra tabela, e2e rebaixado para unidade), escreva nele `noite-divida: #<issue que completa> <o que falta>` e cite a marca na pendência. A fatia dona só fica `feita` quando a marca some; quem completa o teste a apaga no mesmo commit. Sem issue dona, a pendência pede que se crie uma. Não tente de outro jeito a ação recusada.
5. **Nunca, à noite:** presumir regra de negócio; fazer merge (salvo `merge_automatico`, do orquestrador); pôr `revisado-por-humano`; aprovar PR; mexer em área sensível fora de `areas_sensiveis`; instalar dependência fora de `dependencias`; editar `$NOITE_FILA`; usar `AskUserQuestion`; esperar resposta.
6. **Commit a cada marco** na branch da tarefa, em Conventional Commits em português, com o trailer de sempre. Push e PR não são desta sessão.
7. **Contexto longo.** Na 2ª compactação o hook avisa: escreva `$NOITE_HANDOFF` (estado, arquivos, o que falta, tentativas que falharam, próximo passo) e termine com `continuar`.
8. **Fechamento.** Antes de `pronto`, rode o `verificar` e confira cada critério de aceite da issue. A última mensagem termina com:
   ```
   NOITE_STATUS: pronto | continuar | bloqueada
   NOITE_RESUMO: <uma linha: o que ficou feito ou o que trava>
   ```
   O `noite.py` só marca `feita` se o `verificar` dele também passar.

## `ajustar #N` (tarefa já feita com pendência respondida)

Abre quando a tarefa está `feita` com `ajuste_pendente: true`: o responsável respondeu uma pendência dela. 
1. Oriente-se como no `executar`, na branch da tarefa.
2. Carregue `time-de-agentes`. Aplique só as respostas novas: o que muda no código vai ao `worker`, com teste se muda comportamento; resposta que só confirma a recomendação não gera commit.
3. As regras 3 a 5 do `executar` valem aqui. Decisão nova vira pendência.
4. Rode o `verificar` e termine com `NOITE_STATUS` / `NOITE_RESUMO`. Com `pronto` e `verificar` em 0, o `noite.py` roda só o `publicar`.

## `publicar #N` (depois da revisão)

Só com `push_branch` e `abrir_pr` autorizados, depois do `/pr-reviewer <branch>`.

1. Leia o relatório mais recente da branch em `$(git rev-parse --path-format=absolute --git-common-dir)/pr-reviewer/`.
2. Carregue a skill `time-de-agentes`. Achado crítico, alto ou médio: o `worker` corrige, com um teste por achado; confira pelo diff e rode o `verificar`. Sem nova rodada de revisão. Achado que pede decisão do responsável vira pendência e o PR não abre (`bloqueada`).
3. Com as correções feitas, chame o agente `revisor-seguranca` uma vez, sobre o código já corrigido (passo 5 da `review-pr`). Achado crítico, alto ou médio: o `worker` corrige, com um teste por achado; confira pelo diff e rode o `verificar`, sem nova rodada do revisor. Achado que pede decisão do responsável vira pendência e o PR não abre (`bloqueada`). O veredito entra no corpo na linha `- Segurança: **...**`.
4. Carregue as skills `review-pr` e `forja` e monte o corpo seguindo a `review-pr` a partir do passo do corpo (passo 6), gravando-o em arquivo. Push, abertura do PR, selos e a lista "Mudanças na forja" vão pelo agente `forja` (brief com o arquivo do corpo, a base, o título e o selo; a linha "Push autorizado pelo responsável" vale com `push_branch` e `abrir_pr` autorizados). A sessão não roda `gh` nem `glab`. Um PR por fatia, com base em `$NOITE_PR_BASE` (a da fila, ou a branch da fatia de baixo ainda não mergeada: PR empilhado, e a primeira linha do corpo é "Empilhado sobre #<PR da fatia de baixo>: faça o merge daquele antes."). Achado baixo entra como recomendação. Nunca merge, nunca `revisado-por-humano`.
5. Termine com `NOITE_STATUS: pronto`, `NOITE_PR: <número>` e `NOITE_RESUMO`.

## Modo `paperclip` (desde 01/12)

A noite também roda pelo Paperclip (`paperclip.service`, em 127.0.0.1:23517), sem o `noite.py`:

- **23h, rotina "Noite":** o Cérebro lê a `docs/noite-fila.json` com `jq` e cria até 6 tickets `Noite: #N <título>`, com `Modo: noite` e as autorizações de cada tarefa. Cada ticket segue o fluxo do time no Paperclip: fatias pelos Workers, uma revisão final, e push e PR sem pedir. Merge nunca.
- **7h, rotina "Resumo da noite":** o Cérebro abre o ticket de resumo (feitas, bloqueadas, aguardando) e grava as pendências no `docs/noite.md`, no formato acima.
- **`preparar` não muda.** A fila é montada de dia, como sempre.
- **A fila não ganha `status` nesse modo.** O Cérebro pula a tarefa que já tem ticket no Paperclip e confere a dependência no `staging` e no Paperclip, não pelo `status` da fila. Dependência com PR aberto pelo Paperclip vira PR empilhado. Não rode o `noite` local numa noite em que a rotina esteja ativa: os dois pegam a mesma fila, e o `noite.py` refaria o que o Paperclip entregou.
- **A máquina precisa ficar acordada às 23h.** Com ela suspensa, o Paperclip dispara a rotina ao acordar; fora da janela de 22h às 6h o Cérebro fecha a rotina sem criar ticket.
- **Respostas:** comentar no ticket do Paperclip acorda o Cérebro. A resposta escrita só no `docs/noite.md` não acorda ninguém; nesse caso, comente no ticket "respondido no noite.md".
- **Plano B:** `executar`, `ajustar` e `publicar` continuam valendo pelo `noite.py`. Para voltar a ele, pause a rotina "Noite" no painel e rode `noite`.
- Montagem, decisões e resultado dos testes: `~/dev/time-de-agentes-evolucao/PAPERCLIP-SPEC.md`.

## Retomada (o responsável voltou)

O responsável responde no `Resposta:` do `docs/noite.md`. Pendência sem resposta só para as tarefas que dependem dela. Na noite seguinte o `noite.py` copia as respostas para `respostas` da tarefa ("tirar da fila" e "tentar de novo" ele entende). Tarefa `feita` ganha `ajuste_pendente` e passa só pelo `ajustar` e pelo `publicar`.
