# `/modo-noite preparar` (de dia, com o responsável)

Só a sessão de dia lê este arquivo. A sessão da noite não precisa dele. O comportamento completo está em `SPEC.md`, `SPEC-002-trem-com-pulo.md` e `SPEC-003-noite-enxuta.md`, nesta pasta.

1. Leia `docs/noite.md`, se existir. Pendência com `Resposta:` vazio não trava a próxima noite (R-07 da spec 003): a noite começa, as tarefas que dependem dela ficam paradas e o relatório novo lista "#N parada pela P<n>". Mesmo assim, resolva cada pendência aberta com o responsável, uma por modal (`AskUserQuestion`), com a sua recomendação primeiro, e escreva a resposta no campo, para a tarefa voltar à fila. Pendência aceita com teste reduzido vira critério de aceite explícito na issue dona da dívida (ID do teste e o que falta), e dívida sem issue dona ganha issue própria, com o ok do responsável.
2. Leia as issues abertas (`gh issue list --state open --limit 50 --json number,title,labels`, sozinho na linha) e o arquivo de estado do projeto. Plano ou spec aprovada que ainda não virou issue passa pela skill `to-issues`.
3. **Pergunta só antes (R-05).** Antes de a tarefa entrar na fila, um `explorer` (Sonnet) lê a issue e os trechos da spec citados nela e devolve, por tarefa:
   - decisão que a spec não fecha (texto da tela, código de erro, valor, ordem);
   - arquivo de área sensível que a fatia vai tocar e não está liberado (`lib/auth`, migration, papel do banco, `proxy.ts`, CI);
   - pacote que a fatia vai instalar e não está em `dependencias`;
   - dependência de outra tarefa que a issue não declara.

   Cada item vai ao responsável por modal, uma decisão por pergunta, com a recomendação primeiro e um exemplo concreto. A resposta entra em `respostas` da tarefa (ou em `autorizacoes`, quando libera área ou pacote). Resposta que vale para várias tarefas entra uma vez só em `contexto` (lista de `{pergunta, resposta}` no topo da fila). Tarefa com item sem resposta não entra na fila.

   Brief do `explorer` (em inglês; troque os campos entre `<>`):
   ```
   Read-only. For each task below, read the GitHub issue (gh issue view <N> --json title,body,comments --jq '.title, .body, (.comments[]|.body)', alone on the line) and ONLY the spec sections it cites. Do not read anything else in the spec.
   Tasks: <#N, #M, ...>. Spec: <path>. Allowed packages (dependencias): <list>. Allowed sensitive areas (areas_sensiveis): <list>.
   Return, per task, four lists (write "none" when empty), one line per item with the spec section or issue line that shows it:
   1. Decisions the spec leaves open (screen text, error code, value, ordering).
   2. Sensitive files the slice will touch that are not released (lib/auth, migration, database role, proxy.ts, CI).
   3. Packages the slice will install that are not in dependencias (name and exact version if the spec gives it).
   4. Dependencies on other tasks that the issue does not declare in "Bloqueada por".
   Do not guess: if the spec is silent, say so. Max 40 lines total.
   ```
4. Monte a fila com o responsável, por modal, uma decisão por pergunta:
   - quais issues entram e em que ordem. A ordem é o trem: cada tarefa vem depois de todas as dependências dela que estão na fila;
   - o `depende_de` de cada uma, copiado da seção `## Bloqueada por` da issue, só com as issues abertas ou na fila. Não acrescente a tarefa anterior da fila. A branch de uma tarefa nova sai de `origin/<base>` (R-04 da spec 003); só sai da branch de outra tarefa quando ela está em `depende_de` direto e ainda não foi mergeada, e aí o PR é empilhado. Aresta a mais só com o campo `motivo_dependencia`, e com o ok do responsável;
   - os pacotes de cada tarefa: leia a spec e a stack do projeto e liste o que a fatia vai instalar (plugin, adapter, SDK, correção de segurança). Um `researcher` confere no registro os pacotes separados e a versão exata. A lista vai ao responsável e entra em `dependencias` só como `nome@x.y.z`, nunca em texto livre ("better-auth 1.7.x" não cobre o `@better-auth/passkey`);
   - para cada tarefa: a spec aprovada, o `risco` (`alto` para regra de negócio, cálculo, dado ou área sensível; `comum` no resto) e o comando `verificar`, que precisa sair com 0 só quando a tarefa estiver pronta;
   - as autorizações da noite: `push_branch`, `abrir_pr`, `dependencias` liberadas, `areas_sensiveis` liberadas, `advisor_fable`, `merge_automatico`;
   - `revisor_opus` (opcional, padrão false): com true, o prompt `/pr-reviewer` da revisão final ganha um sufixo mandando o `code-reviewer` rodar no Opus com esforço médio em qualquer risco, para poupar a cota semanal do Fable;
   - `merge_automatico`: com veredito `**aprovado**` ou `**aprovado com ajustes**` do revisor e CI verde, a noite faz merge (merge commit) do PR cuja base é a branch base; nunca --admin nem --auto;
   - os tetos. Padrão: 90 min por sessão, 150 turnos, 3 tentativas, 9 h por noite e `teto_sessoes_tarefa` 4 (sessões `executar` e `ajustar` somadas, por tarefa e por noite). Valor acima do padrão em `teto_sessao_min`, `teto_turnos` ou `tentativas_max` só passa com `motivo_tetos` preenchido; sem ele o validador recusa.
5. Recuse, dizendo o motivo, tarefa sem spec aprovada (exceto doc e rascunho de spec), sem `verificar`, com pergunta aberta conhecida ou com issue aberta em `## Bloqueada por` que não está na fila (uma regra ainda em rascunho, por exemplo). Pergunta aberta se resolve agora, não à noite. Confira também que o `verificar` de cada tarefa pode passar só com os pacotes e as áreas liberados.
6. Grave `docs/noite-fila.json` no formato da `SPEC.md` § Fila, com `status: "pendente"`, `tentativas: 0`, `respostas: []` e `noite_atual: null` nas tarefas novas. Tarefa que já estava na fila mantém o que tinha.
7. **Verificação final da ordem**, sempre, antes de mandar rodar: mostre a tabela de conferência (posição, issue, `depende_de`, `Bloqueada por` da issue, bloqueador aberto) e rode o validador (`python3 ~/.claude/skills/modo-noite/noite.py --validar <repo>`, ou o que o `noite` usar). Erro do validador se corrige agora; o `noite` recusa a noite inteira com o mesmo erro.
8. Mostre a fila em tabela (issue, título, risco, verificar, depende de) e as autorizações, e diga: "rode `noite` no terminal do projeto ao sair". A noite não começa sozinha. O `noite` abre sempre uma aba com o `noite ver`, que mostra a sessão em andamento ao vivo; fechada a aba, `noite ver` no repositório abre de novo.
