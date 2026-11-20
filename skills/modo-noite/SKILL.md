---
name: modo-noite
description: Roda tarefas da fila sem supervisão, de noite, uma sessão nova por tarefa, anotando em docs/noite.md o que depende do responsável. Use quando o responsável pedir "modo noite", "/modo-noite preparar", "monta a fila da noite", "vou dormir, roda isso", ou quando a sessão for aberta pelo orquestrador com "/modo-noite executar #N" ou "/modo-noite publicar #N".
argument-hint: "preparar | executar #N | publicar #N"
---

# Modo noite

A noite é um orquestrador (`noite.py`) que abre uma sessão `claude -p` nova por tarefa da fila, confere o resultado pelo comando de verificação e anota em `docs/noite.md` tudo o que depende do responsável. O comportamento completo e os critérios estão em `SPEC.md`, nesta pasta; esta skill diz o que a sessão faz em cada modo.

Arquivos no projeto, todos fora do git (`.git/info/exclude`):
- `docs/noite-fila.json`: a fila, com as autorizações da noite. Só o `noite.py` muda o `status`.
- `docs/noite.md`: relatório da noite e pendências com o campo `Resposta:`.
- `.noite/`: handoffs (`handoff-<N>.md`), logs, lock e contadores.

## `preparar` (de dia, com o responsável)

1. Leia `docs/noite.md`, se existir. Pendência com `Resposta:` vazio trava a próxima noite: resolva cada uma com o responsável, uma por modal (`AskUserQuestion`), com a sua recomendação primeiro, e escreva a resposta no campo. Pendência aceita com teste reduzido vira critério de aceite explícito na issue dona da dívida (ID do teste e o que falta), e dívida sem issue dona ganha issue própria, com o ok do responsável. Só depois siga.
2. Leia as issues abertas (`gh issue list --state open --limit 50 --json number,title,labels`, sozinho na linha) e o arquivo de estado do projeto. Plano ou spec aprovada que ainda não virou issue passa pela skill `to-issues`.
3. Monte a fila com o responsável, por modal, uma decisão por pergunta:
   - quais issues entram e em que ordem. A ordem é o trem: cada tarefa vem depois de todas as dependências dela que estão na fila;
   - o `depende_de` de cada uma, copiado da seção `## Bloqueada por` da issue, só com as issues abertas ou na fila. Não acrescente a tarefa anterior da fila: o `noite.py` já empilha cada fatia na última feita e pula só quem depende de verdade de uma bloqueada. Aresta a mais só com o campo `motivo_dependencia`, e com o ok do responsável;
   - os pacotes de cada tarefa: leia a spec e a stack do projeto e liste o que a fatia vai instalar (plugin, adapter, SDK, correção de segurança). Um `researcher` confere no registro os pacotes separados e a versão exata. A lista vai ao responsável e entra em `dependencias` só como `nome@x.y.z`, nunca em texto livre ("better-auth 1.7.x" não cobre o `@better-auth/passkey`);
   - para cada tarefa: a spec aprovada, o `risco` (`alto` para regra de negócio, cálculo, dado ou área sensível; `comum` no resto) e o comando `verificar`, que precisa sair com 0 só quando a tarefa estiver pronta;
   - as autorizações da noite: `push_branch`, `abrir_pr`, `dependencias` liberadas, `areas_sensiveis` liberadas, `advisor_fable`, `merge_automatico`;
   - `revisor_opus` (opcional, padrão false): com true, o prompt `/pr-reviewer` da revisão final ganha um sufixo mandando o `code-reviewer` rodar no Opus com esforço médio (sem `model: fable`, com `effort: medium`) em qualquer risco, para poupar a cota semanal do Fable;
   - `merge_automatico`: com veredito `**aprovado**` ou `**aprovado com ajustes**` do revisor (Opus ou Fable) e CI verde, a noite faz merge (merge commit) do PR cuja base é a branch base; nunca --admin nem --auto;
   - os tetos, se forem diferentes do padrão (90 min e 150 turnos por sessão, 3 tentativas, 9 h por noite).
4. Recuse, dizendo o motivo, tarefa sem spec aprovada (exceto doc e rascunho de spec), sem `verificar`, com pergunta aberta conhecida ou com issue aberta em `## Bloqueada por` que não está na fila (uma regra ainda em rascunho, por exemplo). Pergunta aberta se resolve agora, não à noite. Confira também que o `verificar` de cada tarefa pode passar só com os pacotes e as áreas liberados.
5. Grave `docs/noite-fila.json` no formato da `SPEC.md` § Fila, com `status: "pendente"`, `tentativas: 0`, `respostas: []` e `noite_atual: null` nas tarefas novas. Tarefa que já estava na fila mantém o que tinha.
6. **Verificação final da ordem**, sempre, antes de mandar rodar: mostre a tabela de conferência (posição, issue, `depende_de`, `Bloqueada por` da issue, bloqueador aberto) e rode o validador (`python3 ~/.claude/skills/modo-noite/noite.py --validar <repo>`, ou o que o `noite` usar). Erro do validador se corrige agora; o `noite` recusa a noite inteira com o mesmo erro.
7. Mostre a fila em tabela (issue, título, risco, verificar, depende de) e as autorizações, e diga: "rode `noite` no terminal do projeto ao sair". A noite não começa sozinha. O `noite` abre sempre uma aba com o `noite ver`, que mostra a sessão em andamento ao vivo; fechada a aba, `noite ver` no repositório abre de novo.

## `executar #N` (sessão da noite, ninguém olhando)

O orquestrador passa `NOITE_REPO`, `NOITE_MD`, `NOITE_FILA`, `NOITE_DIR`, `NOITE_ISSUE`, `NOITE_WORKTREE` e `NOITE_HANDOFF`. A sessão roda na worktree da noite, na branch da tarefa.

1. **Orientação, nesta ordem, antes de qualquer mudança:**
   1. a issue #N (`gh issue view N --json title,body,comments --jq '.title, .body, (.comments[]|.body)'`, sozinho na linha; o `--comments` sem `--json` falha com erro de GraphQL);
   2. a spec da tarefa;
   3. a entrada da tarefa em `$NOITE_FILA`, principalmente `respostas`, que são decisões do responsável e valem como contrato;
   4. `$NOITE_HANDOFF`, se existir;
   5. a seção da tarefa em `$NOITE_MD`;
   6. `git log --oneline -20`.

   Depois rode os testes que já passavam, para saber se a base está verde.
2. **Carregue a skill `time-de-agentes` (ferramenta Skill) antes de qualquer trabalho e siga-a exatamente como de dia.** O fluxo é o mesmo: critérios de aceite primeiro, `explorer` para leitura ampla, `researcher` para doc externa, código só pelo `worker` com TDD e brief completo em inglês, conferência de cada diff do worker, `spec-writer` no Fable quando a tarefa for escrever spec de regra, cálculo ou dado, skills do projeto (design system, TDD, migration) quando a área pedir. Use o advisor quando estiver em dúvida sobre o caminho, se `advisor_fable` estiver ligado. A noite troca só três coisas:
   - pergunta por modal (`AskUserQuestion`) vira pendência no `$NOITE_MD`;
   - aprovação do responsável não existe à noite: a spec já chega aprovada pela fila, e o que precisaria de aprovação nova vira pendência;
   - a revisão final e o PR não são desta sessão: o orquestrador abre `/pr-reviewer` e `publicar` em sessões novas.
3. **Contexto curto.** Comando com saída longa vai para arquivo e só o fim entra na conversa:
   ```
   comando > "$NOITE_DIR/logs/<nome>.log" 2>&1; tail -20 "$NOITE_DIR/logs/<nome>.log"
   ```
   Não releia arquivo grande que já leu; use `grep`. Não recapitule o que fez.
4. **Quando precisar do responsável** (decisão de regra, escolha que a spec não cobre, ação recusada pelo classificador ou por um hook), acrescente uma pendência em `$NOITE_MD`, na seção `## Pendências (responda no campo Resposta)`, com o próximo número livre:
   ```
   ### P<n> · #N · <título curto>
   Pergunta: <a decisão, em uma frase>
   Exemplo: <caso concreto com valores>
   Recomendação: <o que você faria e por quê>
   Parado: <o que fica sem fazer até a resposta>

   **Resposta:** 

   ---
   ```
   O formato é lido por script e falha fechado: o título precisa ser exatamente `### P<n> · #<issue> · <título>`, com o ponto médio `·`. Deixe uma linha em branco antes e depois de `**Resposta:**`, com o campo vazio, e feche a pendência com `---`, para o responsável achar o campo de olho. Escreva `Resposta` só como último campo de uma pendência, nunca em outro lugar do arquivo. Fora desse formato, o `noite` recusa a próxima noite até alguém corrigir o arquivo. Não apague nem reescreva pendência que já existe e mantenha o título `## Pendências (responda no campo Resposta)`.

   **Teste reduzido é dívida com dono.** Se você roda um teste de aceite só em parte (outra tabela, e2e rebaixado para unidade, metade do caso), escreva no teste um comentário `noite-divida: #<issue que completa> <o que falta>` e cite a marca na pendência. A fatia dona só fica `feita` quando a marca some, e quem completa o teste apaga a marca no mesmo commit. Sem issue dona, a pendência pede que se crie uma.

   Não tente a mesma ação recusada de outro jeito. Se o resto da tarefa não depende da resposta, siga com ele; se depende, termine com `bloqueada`.
5. **Nunca, à noite:** presumir regra de negócio; fazer merge (salvo `merge_automatico`, feito pelo orquestrador, nunca pela sessão); pôr o rótulo `revisado-por-humano`; aprovar PR; mexer em área sensível fora de `areas_sensiveis`; instalar dependência fora de `dependencias`; editar `$NOITE_FILA`; usar `AskUserQuestion`; esperar resposta.
6. **Commit a cada marco** na branch da tarefa, em Conventional Commits, em português, com o trailer de sempre. Push e PR não são desta sessão.
7. **Contexto longo.** Na 2ª compactação, o hook avisa: pare o trabalho novo, escreva `$NOITE_HANDOFF` (estado, arquivos mexidos, o que falta, tentativas que falharam, próximo passo) e termine com `continuar`. A próxima sessão começa por ele.
8. **Fechamento.** Antes de `pronto`, rode o `verificar` da fila e confira cada critério de aceite da issue. A última mensagem termina com:
   ```
   NOITE_STATUS: pronto | continuar | bloqueada
   NOITE_RESUMO: <uma linha: o que ficou feito ou o que trava>
   ```
   O `noite.py` só marca a tarefa como feita se o `verificar` dele também passar.

## `ajustar #N` (sessão da noite, tarefa já feita com pendência respondida)

O `noite.py` abre esta sessão quando a tarefa está `feita` e tem `ajuste_pendente: true`: o responsável respondeu uma pendência dela. A tarefa não volta a `pendente` e não refaz a execução nem a revisão.

1. Oriente-se como no `executar` (issue, spec, `respostas` da tarefa em `$NOITE_FILA`, seção da tarefa em `$NOITE_MD`, `git log --oneline -20`), na branch existente da tarefa.
2. Carregue a skill `time-de-agentes`. Aplique **só** as respostas novas: o que a resposta muda no código vai ao `worker`, com um teste quando muda comportamento; resposta que só confirma a recomendação e não muda código não gera commit. Mudança de doc ou de spec pedida pela resposta vira nota para o corpo do PR, não PR novo.
3. Resposta que abre decisão nova vira pendência, como no `executar`, e a sessão termina `bloqueada`.
4. Rode o `verificar` da fila e termine com o bloco `NOITE_STATUS` / `NOITE_RESUMO`. Com `pronto` e o `verificar` em 0, o `noite.py` roda só a sessão `publicar`, sem nova `/pr-reviewer`.

## `publicar #N` (sessão da noite, depois da revisão)

Roda só quando a fila autoriza `push_branch` e `abrir_pr`, depois da sessão `/pr-reviewer <branch>`.

1. Leia o relatório da revisão em `$(git rev-parse --path-format=absolute --git-common-dir)/pr-reviewer/`, o mais recente da branch.
2. Carregue a skill `time-de-agentes`. Achado crítico, alto ou médio: o `worker` corrige, com um teste por achado; você confere pelo diff e roda o `verificar`. Não há nova rodada de revisão. Achado que exige decisão do responsável vira pendência e o PR não é aberto (termine com `bloqueada`).
3. Carregue a skill `review-pr` (ferramenta Skill) e a skill `forja`, e abra o PR seguindo a `review-pr` a partir do passo do corpo. Um PR por fatia, sempre. A base do PR é `$NOITE_PR_BASE`: a base da fila, ou a branch da fatia de baixo quando esta saiu dela e ela ainda não foi mergeada (PR empilhado, para o diff mostrar só esta fatia). No PR empilhado, a primeira linha do corpo é "Empilhado sobre #<PR da fatia de baixo>: faça o merge daquele antes." Corpo no padrão, selo da revisão feita, comentário "Mudanças na forja". Achado baixo entra como recomendação no corpo. Nunca merge, nunca `revisado-por-humano`.
4. Termine com `NOITE_STATUS: pronto`, `NOITE_PR: <número>` e `NOITE_RESUMO`.

## Retomada (o responsável voltou)

O responsável responde no `docs/noite.md`, no campo `Resposta:` de cada pendência. O `noite` recusa enquanto houver pendência sem resposta. Na noite seguinte, o `noite.py` copia as respostas para `respostas` da tarefa e devolve a tarefa à fila; "tirar da fila" e "tentar de novo" são respostas que o script entende. Tarefa já `feita` continua `feita`: ganha `ajuste_pendente` e passa só pelo `ajustar` e pelo `publicar`. As fatias empilhadas em cima dela recebem o ajuste por `git merge` antes da próxima sessão delas.
