---
name: modo-noite
description: Roda tarefas da fila sem supervisão, de noite, uma sessão nova por tarefa, anotando em docs/noite.md o que depende do responsável. Use quando o responsável pedir "modo noite", "/modo-noite preparar", "monta a fila da noite", "vou dormir, roda isso", ou quando a sessão for aberta pelo orquestrador com "/modo-noite executar #N", "/modo-noite ajustar #N" ou "/modo-noite publicar #N".
argument-hint: "preparar | executar #N | ajustar #N | publicar #N"
---

# Modo noite

A noite é um orquestrador (`noite.py`) que abre uma sessão `claude -p` nova por tarefa da fila, confere o resultado pelo comando de verificação e anota em `docs/noite.md` o que depende do responsável. Comportamento e critérios: `SPEC.md`, `SPEC-002-trem-com-pulo.md` e `SPEC-003-noite-enxuta.md`, nesta pasta.

Arquivos no projeto, todos fora do git: `docs/noite-fila.json` (a fila e as autorizações; só o `noite.py` muda o `status`), `docs/noite.md` (relatório e pendências com o campo `Resposta:`) e `.noite/` (handoffs, lock, e em `noites/<id>/` os logs e arquivos temporários).

## `preparar` (de dia, com o responsável)

Leia `PREPARAR.md`, nesta pasta, e siga-o. A sessão da noite não lê esse arquivo.

## `executar #N` (sessão da noite, ninguém olhando)

O orquestrador passa `NOITE_REPO`, `NOITE_MD`, `NOITE_FILA`, `NOITE_DIR`, `NOITE_TMP`, `NOITE_ISSUE`, `NOITE_WORKTREE` e `NOITE_HANDOFF`. A sessão roda na worktree da noite, na branch da tarefa, sem servidor MCP. A sessão principal não lê imagem nem arquivo acima de 40 KB sem `offset` e `limit`: leitura grande vai para um subagente.

1. **Orientação, nesta ordem, antes de qualquer mudança:**
   1. a issue #N (`gh issue view N --json title,body,comments --jq '.title, .body, (.comments[]|.body)'`, sozinho na linha);
   2. a spec da tarefa, só as seções que a issue cita;
   3. `contexto` e a entrada da tarefa em `$NOITE_FILA`, sem ler a fila inteira. Valem como contrato: `jq --argjson n "$NOITE_ISSUE" '{contexto, tarefa: (.tarefas[] | select(.issue == $n))}' "$NOITE_FILA"`;
   4. `$NOITE_HANDOFF`, se existir;
   5. a seção da tarefa em `$NOITE_MD`;
   6. `git log --oneline -20`.

   Depois rode os testes que já passavam, para saber se a base está verde.
2. **Carregue a skill `time-de-agentes` (ferramenta Skill) antes de qualquer trabalho e siga-a como de dia.** Critérios de aceite primeiro, `explorer` para leitura ampla, `researcher` para doc externa, código só pelo `worker` com TDD e brief completo em inglês, `spec-writer` no Fable quando a tarefa for escrever spec de regra, cálculo ou dado, skills do projeto quando a área pedir. Advisor só se `advisor_fable` estiver ligado. A noite troca três coisas:
   - pergunta por modal (`AskUserQuestion`) vira pendência no `$NOITE_MD`;
   - aprovação do responsável não existe: a spec já chega aprovada pela fila, e o que precisaria de aprovação nova vira pendência;
   - a revisão final e o PR não são desta sessão: o orquestrador abre `/pr-reviewer` e `publicar` em sessões novas.
3. **Contexto curto.** A sessão principal delega ao `explorer` ou ao `worker` a leitura de seção grande de spec, diff e screenshot, e recebe só o resumo. Confira o diff do worker com `git diff --stat` e leia só os trechos que importam (`git diff -U3 -- <arquivo>`). Arquivo temporário e comando com saída longa vão para `$NOITE_TMP`, e só o fim entra na conversa:
   ```
   comando > "$NOITE_TMP/<nome>.log" 2>&1; tail -20 "$NOITE_TMP/<nome>.log"
   ```
   Não releia arquivo grande que já leu; use `grep`. Não recapitule o que fez.
4. **A noite nunca espera nem pergunta.** Dúvida de regra, escolha que a spec não cobre ou ação recusada pelo classificador ou por um hook vira uma pendência em `$NOITE_MD`, na seção `## Pendências (responda no campo Resposta)`, com o próximo número livre, e a sessão continua com tudo o que não depende dela. Termina `bloqueada` só quando nada mais da tarefa pode andar sem a resposta.
   ```
   ### P<n> · #N · <título curto>
   Pergunta: <a decisão, em uma frase>
   Exemplo: <caso concreto com valores>
   Recomendação: <o que você faria e por quê>
   Parado: <o que fica sem fazer até a resposta>

   **Resposta:** 

   ---
   ```
   O formato é lido por script e falha fechado: o título é exatamente `### P<n> · #<issue> · <título>`, com o ponto médio `·`. Deixe uma linha em branco antes e depois de `**Resposta:**`, com o campo vazio, e feche com `---`. Escreva `Resposta` só como último campo de uma pendência. Não apague nem reescreva pendência existente e mantenha o título da seção.

   **Teste reduzido é dívida com dono.** Se um teste de aceite roda só em parte (outra tabela, e2e rebaixado para unidade, metade do caso), escreva nele um comentário `noite-divida: #<issue que completa> <o que falta>` e cite a marca na pendência. A fatia dona só fica `feita` quando a marca some, e quem completa o teste apaga a marca no mesmo commit. Sem issue dona, a pendência pede que se crie uma.

   Não tente a mesma ação recusada de outro jeito.
5. **Nunca, à noite:** presumir regra de negócio; fazer merge (salvo `merge_automatico`, feito pelo orquestrador); pôr o rótulo `revisado-por-humano`; aprovar PR; mexer em área sensível fora de `areas_sensiveis`; instalar dependência fora de `dependencias`; editar `$NOITE_FILA`; usar `AskUserQuestion`; esperar resposta.
6. **Commit a cada marco** na branch da tarefa, em Conventional Commits, em português, com o trailer de sempre. Push e PR não são desta sessão.
7. **Contexto longo.** Na 2ª compactação o hook avisa: pare o trabalho novo, escreva `$NOITE_HANDOFF` (estado, arquivos mexidos, o que falta, tentativas que falharam, próximo passo) e termine com `continuar`.
8. **Fechamento.** Antes de `pronto`, rode o `verificar` da fila e confira cada critério de aceite da issue. A última mensagem termina com:
   ```
   NOITE_STATUS: pronto | continuar | bloqueada
   NOITE_RESUMO: <uma linha: o que ficou feito ou o que trava>
   ```
   O `noite.py` só marca a tarefa como feita se o `verificar` dele também passar.

## `ajustar #N` (tarefa já feita com pendência respondida)

O `noite.py` abre esta sessão quando a tarefa está `feita` com `ajuste_pendente: true`: o responsável respondeu uma pendência dela. Não refaz a execução nem a revisão.

1. Oriente-se como no `executar`, na branch existente da tarefa.
2. Carregue a skill `time-de-agentes`. Aplique só as respostas novas: o que a resposta muda no código vai ao `worker`, com um teste quando muda comportamento; resposta que só confirma a recomendação não gera commit. Mudança de doc ou de spec pedida vira nota para o corpo do PR.
3. As regras 3 a 5 do `executar` valem aqui: a sessão não espera nem pergunta. Resposta que abre decisão nova vira pendência, e a sessão termina `bloqueada` se nada mais puder andar.
4. Rode o `verificar` e termine com o bloco `NOITE_STATUS` / `NOITE_RESUMO`. Com `pronto` e o `verificar` em 0, o `noite.py` roda só a sessão `publicar`.

## `publicar #N` (depois da revisão)

Roda só quando a fila autoriza `push_branch` e `abrir_pr`, depois da sessão `/pr-reviewer <branch>`.

1. Leia o relatório da revisão em `$(git rev-parse --path-format=absolute --git-common-dir)/pr-reviewer/`, o mais recente da branch.
2. Carregue a skill `time-de-agentes`. Achado crítico, alto ou médio: o `worker` corrige, com um teste por achado; você confere pelo diff e roda o `verificar`. Não há nova rodada de revisão. Achado que exige decisão do responsável vira pendência e o PR não é aberto (termine com `bloqueada`).
3. Carregue as skills `review-pr` e `forja` e abra o PR seguindo a `review-pr` a partir do passo do corpo. Um PR por fatia. A base do PR é `$NOITE_PR_BASE`: a base da fila, ou a branch da fatia de baixo quando esta saiu dela e ela não foi mergeada (PR empilhado). No PR empilhado, a primeira linha do corpo é "Empilhado sobre #<PR da fatia de baixo>: faça o merge daquele antes." Corpo no padrão, selo da revisão, comentário "Mudanças na forja". Achado baixo entra como recomendação. Nunca merge, nunca `revisado-por-humano`.
4. Termine com `NOITE_STATUS: pronto`, `NOITE_PR: <número>` e `NOITE_RESUMO`.

## Retomada (o responsável voltou)

O responsável responde no `docs/noite.md`, no campo `Resposta:`. Pendência sem resposta não impede a noite: só as tarefas que dependem dela ficam paradas. Na noite seguinte o `noite.py` copia as respostas para `respostas` da tarefa e a devolve à fila; "tirar da fila" e "tentar de novo" são respostas que o script entende. Tarefa `feita` continua `feita`: ganha `ajuste_pendente` e passa só pelo `ajustar` e pelo `publicar`. As fatias empilhadas nela recebem o ajuste por `git merge` antes da próxima sessão.
