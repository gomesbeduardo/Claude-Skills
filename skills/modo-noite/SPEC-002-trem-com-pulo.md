# Spec 002 do modo noite: trem com pulo, retomada sem refazer e fila validada

Status: aprovada pelo Gomes em 19/11/2026, por modal. Depois de aprovada, o texto entra na `SPEC.md` (seções Fila, `preparar`, `noite` e `noite.py`).

## Pedido literal

"Tivemos um erro na montagem da fila que causou o bloqueio das fatias. Estude o erro, encontre o que causou e pesquise meios de arrumar. [...] Não posso ter falhas, isso me custa bastante tempo."

Decisões por modal em 19/11:
- Base: "Trem com pulo, e verificação sobre a ordem das fatias uma última vez. O que ferrou foi deixar dependências à frente de uma tarefa que dependia dela."
- Retomada de tarefa feita: ajuste curto.
- Fatias com bloqueador aberto (#34 no PathWise): saem da fila até a aprovação.
- Implementação: `worker` agora, com teste que reproduz a noite de 19/11.

## Problema

Diagnóstico completo em `/home/gomes/dev/plataforma_financeiro/.noite/diagnostico-fila-20261119.md`. Em resumo:
1. O `noite.py` escolhe como base a primeira dependência feita na mesma noite. Para contornar isso, a fila do PathWise virou cadeia linear, e o bloqueio da #13 parou 9 de 12 fatias.
2. Dependência feita em noite anterior e ainda não mergeada cai em `origin/<base>`, sem o código dela.
3. Resposta a pendência de tarefa `feita` devolve a tarefa a `pendente` e refaz execução, revisão e publicação.
4. `validar_fila` não confere ordem, dependências, bloqueador aberto nem o formato de `dependencias`; o texto livre "better-auth 1.7.x exato" deixou o `@better-auth/passkey` de fora.

## Regras

**R-01. Ordem da fila é o trem.** A lista `tarefas` é a ordem de execução e de empilhamento. Toda issue de `depende_de` que está na fila aparece antes da tarefa que depende dela. Issue de `depende_de` fora da fila precisa estar fechada.

**R-02. `depende_de` vem da issue.** Quando o corpo da issue tem a seção `## Bloqueada por`, o `depende_de` tem exatamente as issues citadas ali que ainda importam (abertas ou na fila). Aresta a mais exige o campo `motivo_dependencia` na tarefa, com uma frase. Issue sem a seção não é comparada.

**R-03. Bloqueador aberto recusa a tarefa.** Issue citada em `## Bloqueada por` que está aberta e não está na fila recusa a tarefa, com o nome da issue no erro.

**R-04. `dependencias` só com versão exata.** Cada item de `autorizacoes.dependencias` segue `nome@versão` (nome com ou sem escopo, versão `x.y.z` com sufixo opcional). Texto livre é recusado com a linha.

**R-05. Base pela ponta do trem.** Ao criar a branch de uma tarefa nova, a base é a branch da última tarefa `feita`, na ordem da fila, cuja branch existe e ainda não está em `origin/<base>` (`git merge-base --is-ancestor <branch> origin/<base>` sai com 1). Vale também para tarefa feita em noite anterior. Sem nenhuma, a base é `origin/<base>`.

**R-06. Conferência antes de gastar sessão.** Antes de abrir a sessão `executar`, o `noite.py` confere que a base (ou a branch existente, na retomada) contém a branch de toda dependência da fila, direta ou indireta, que não esteja mergeada em `origin/<base>`. Se a branch existente da tarefa não contém a ponta atual de uma dependência (porque ela recebeu ajuste), o script faz `git merge --no-edit` da dependência na branch da tarefa; com conflito, aborta o merge. Se a conferência falhar, a tarefa fica `bloqueada` com pendência que diz qual dependência falta, sem abrir sessão.

**R-07. Pulo.** Tarefa `bloqueada` ou `desistida` sai do trem: quem depende dela, direta ou indiretamente, fica `pendente` e não roda; as outras seguem em cima da última `feita`. O `docs/noite.md` lista as puladas e por quem ("#29 pulada: depende da #13, bloqueada").

**R-08. Retomada de tarefa feita.** Resposta a pendência de tarefa `feita` não muda o `status`. A resposta entra em `respostas` e a tarefa ganha `ajuste_pendente: true`. Na noite seguinte, antes das tarefas novas, a tarefa roda uma sessão `/modo-noite ajustar #N` na branch existente, que aplica só as respostas (pelo `worker`, com teste quando muda comportamento) e termina com o bloco de status. Com `pronto` e o `verificar` em 0, roda só a sessão `publicar`, sem nova `/pr-reviewer` (regra de revisão: sem rodada depois de correção), e `ajuste_pendente` volta a `false`. Com `bloqueada`, vale o fluxo normal de pendência. Vale também para tarefa `feita` com `publicar_pendente`: a resposta liga `ajuste_pendente` e o ajuste roda antes da publicação (decisão de 19/11, a partir da P20 da #12: "Segurar o PR da #12 até ligar o banco real"). Tarefa `feita` nunca volta a `pendente`, `bloqueada` nem `desistida` por falha de ajuste ou de publicação: a falha vira pendência e a tarefa continua `feita`, com `ajuste_pendente` ou `publicar_pendente` ligado. Tarefa `feita` cuja branch já está em `origin/<base>` (PR mergeado) não ganha ajuste: a resposta entra em `respostas` e o `noite.md` anota "respostas da #N chegaram depois do merge; o que pedir código vira trabalho de dia" (decisão de 19/11, caso da #11 com o PR #38). A publicação segue com uma exceção que decorre da regra de revisão (no máximo uma final, sem rodada depois de correção): a revisão que terminou sem erro grava `revisao_feita: true` na tarefa, e a publicação repetida numa noite seguinte (depois de um ajuste ou de um `publicar` bloqueado, como a #12 em 19/11) pula a `/pr-reviewer`. Só repete a revisão a tarefa cuja sessão de revisão falhou. Tarefa revisada pelo código antigo, sem o campo, conta como revisada quando existe relatório da `pr-reviewer` para a branch dela em `<git-common-dir>/pr-reviewer/<branch com / trocada por ->-*.md` (decisão de 19/11).

**R-09. Verificação final da ordem.** O `/modo-noite preparar` termina com uma tabela de conferência (posição, issue, `depende_de`, `Bloqueada por` da issue, bloqueador aberto) e roda o validador antes de mandar rodar `noite`. O `noite` roda o mesmo validador ao começar e recusa a noite inteira se ele falhar, com cada erro numa linha. Sem opção para forçar.

**R-10. Pacotes por fatia no `preparar`.** Para cada tarefa, a sessão lista os pacotes que a fatia vai instalar, tirados da spec e da stack do projeto, e um `researcher` confere no registro os pacotes separados (plugin, adapter, SDK) e a versão exata. A lista vai ao Gomes por modal antes de entrar em `dependencias`. O `verificar` de cada tarefa precisa poder passar só com o que foi liberado.

**R-11. Um PR por fatia, com o diff só da fatia.** Pedido do Gomes em 19/11: "a noite deve se atentar de abrir um PR por feature, exemplo: Login tem PR diferente de Cartões. Evita confusão e eu sei exatamente o que foi feito em cada parte da noite." Cada tarefa abre o seu PR. Quando a branch da tarefa saiu da branch de outra fatia ainda não mergeada (R-05), o PR é aberto com base nessa branch (PR empilhado), e não na `<base>` da fila; assim o diff mostra só a fatia. A revisão final (`/pr-reviewer`) recebe a mesma base e revisa só o diff da fatia. O corpo do PR diz, na primeira linha, "Empilhado sobre #<PR da fatia de baixo>: faça o merge daquele antes". O `noite.md` mostra, na tabela de resumo, a base de cada PR. No começo de cada noite, o `noite.py` confere os PRs abertos da fila cuja base já foi mergeada na `<base>` e troca a base deles para a `<base>` (`gh pr edit <n> --base <base>`), anotando no `noite.md`.

**R-12. Teste reduzido vira dívida com dono.** Achado de outra sessão em 19/11: o `verificar` só confere que existe um teste com o ID ("001 T55"), então um teste reduzido (outra tabela, e2e rebaixado para unidade, parte do caso) passa, e a fatia que deveria completá-lo passa também sem completar.
- Quando a sessão da noite reduz um teste de aceite, ela escreve no teste uma linha de comentário `noite-divida: #<issue que completa> <o que falta>` e cita a marca na pendência. A SKILL obriga.
- Antes de marcar uma tarefa como `feita` (depois do `verificar` em 0), o `noite.py` procura na worktree marcas `noite-divida: #<esta issue>`. Se houver, a tentativa falha com "dívida aberta: <arquivo>:<linha>" e a tarefa não fica `feita`.
- O validador recusa a fila quando há marca apontando para issue fechada ou para issue que não existe ("dívida esquecida").
- No `preparar` e ao responder pendências, toda pendência aceita com teste reduzido vira critério de aceite explícito na issue dona da dívida (com o ID do teste e o que falta). Dívida sem issue dona (como o e2e das P12 e P22) ganha issue própria antes da noite.

## Critérios de aceite

- **C1 (R-05, R-07).** Dado a fila de 19/11 do PathWise com o grafo das issues (11; 12←11; 13←12; 29←12; 14←11,12; 15←14; 16←15; 17←15; 18←15,17; 20←15,17; 22←12; 30←12,14) e a #13 terminando `bloqueada`, quando a noite roda, então as outras 11 rodam, cada uma com base na ponta do trem (29 sai da 12, 14 da 29, 15 da 14, ..., 30 da 22) e o `noite.md` não lista nenhuma pulada.
- **C2 (R-07).** Dado o mesmo grafo e a #14 terminando `bloqueada`, então #15, #16, #17, #18, #20 e #30 ficam `pendente` e listadas como puladas por causa da #14, e #22 roda com base na #29.
- **C3 (R-05).** Dado #11 e #12 `feita` numa noite anterior, com branch e sem merge em `origin/staging`, quando a #29 (depende de #12) começa, então a branch dela sai da branch da #12, não de `origin/staging`.
- **C4 (R-05).** Dado a branch da #11 já contida em `origin/staging` (mergeada), quando a #12 começa, então a base é `origin/staging`.
- **C5 (R-06).** Dado a #14 na fila depois da #11 e sem a #12 na base (ordem quebrada à mão na fila), quando a noite chega nela, então a #14 fica `bloqueada` com pendência "a base não contém a #12", e nenhuma sessão é aberta.
- **C6 (R-06).** Dado a #13 com branch existente criada sobre a #12, e a #12 com um commit novo de ajuste, quando a #13 retoma, então a branch da #13 recebe o merge da #12 antes da sessão; com conflito, o merge é abortado e a #13 fica `bloqueada` com pendência.
- **C7 (R-08).** Dado a #11 `feita`, com PR #38, e a P1 respondida, quando a noite começa, então a #11 continua `feita`, roda uma sessão `ajustar` e uma `publicar`, nenhuma `/pr-reviewer`, e `ajuste_pendente` termina `false`.
- **C8 (R-01, R-09).** Dado a #29 antes da #12 na lista, com `depende_de: [12]`, quando o Gomes roda `noite`, então ele recusa com "tarefa #29 está antes da #12, de quem depende" e não abre nada.
- **C9 (R-02).** Dado a #29 com `depende_de: [13, 12]` e a issue dizendo só #12, quando o `noite` valida, então recusa com "tarefa #29: #13 não está em Bloqueada por da issue; tire ou explique em motivo_dependencia".
- **C10 (R-03).** Dado a #14 com a #34 aberta em `Bloqueada por` e a #34 fora da fila, quando o `noite` valida, então recusa com "tarefa #14: bloqueada pela #34, aberta e fora da fila".
- **C11 (R-04).** Dado `dependencias` com "zod 4", quando o `noite` valida, então recusa com "dependencias: 'zod 4' sem versão exata (use nome@x.y.z)"; com `@better-auth/passkey@1.7.21` e `zod@4.1.12`, aceita.
- **C13 (R-11).** Dado a #12 com branch saída da #11 (PR #38 aberto, sem merge), quando a #12 é publicada, então a revisão roda com base `noite/11-...`, o PR da #12 é criado com `--base noite/11-...`, o corpo começa com "Empilhado sobre #38" e o resumo do `noite.md` mostra essa base.
- **C14 (R-11).** Dado o PR da #12 com base `noite/11-...` e a branch da #11 já contida em `origin/staging`, quando a noite começa, então o `noite.py` chama `gh pr edit <PR da #12> --base staging` e anota a troca.
- **C15 (R-11).** Dado a #11 com branch saída de `origin/staging`, quando é publicada, então o PR tem base `staging` e o corpo não fala em empilhamento.
- **C16 (R-12).** Dado um teste com a linha `// noite-divida: #14 T55 sobre conta` e a sessão da #14 terminando `pronto` com o `verificar` em 0, quando o `noite.py` confere, então a #14 não fica `feita` e a tentativa registra "dívida aberta: <arquivo>:<linha>".
- **C17 (R-12).** Dado o mesmo cenário com a marca removida pela sessão, então a #14 fica `feita`.
- **C18 (R-12).** Dado uma marca `noite-divida: #33 ...` com a #33 fechada, quando o `noite` valida, então recusa com "dívida esquecida: <arquivo>:<linha> aponta para a #33, fechada".
- **C12.** A suíte atual da skill (125 testes) continua verde.

## Testes de aceite

Em `testes/test_noite.py`, com o `claude` e o `gh` falsos de `testes/falsos/` e repositórios git temporários:
- T1 reproduz C1: 12 tarefas, a falsa da #13 devolve `bloqueada`; confere `status` final e a base de cada branch (`git merge-base --is-ancestor`).
- T2 a T7 reproduzem C2 a C7, um teste por critério.
- T8 a T11 reproduzem C8 a C11 chamando o validador e o lançador, conferindo o texto do erro e que nenhuma sessão foi aberta.
- Cada teste cita o critério no nome (`test_c1_trem_pula_bloqueada`).

## Fora do escopo

- Branches irmãs e execução em paralelo.
- Atualizar o git da máquina (2.34.1) para ter `rebase --update-refs`.
- Mexer na fila do PathWise: isso é o `/modo-noite preparar` da próxima noite, com as pendências respondidas.

## Perguntas respondidas (19/11)

1. R-06, atualizar a branch filha: `git merge` da dependência, sem reescrever branch enviada; com conflito, aborta e vira pendência.
2. R-02, issue sem `## Bloqueada por`: a comparação é pulada; a ordem (R-01) é conferida sempre.
