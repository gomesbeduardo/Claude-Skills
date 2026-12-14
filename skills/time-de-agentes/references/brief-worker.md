# Brief do worker e conferência da entrega (referência da time-de-agentes)

Índice:

- Despacho (passo 4 do fluxo): suíte completa, paralelismo, escopo fechado
- Brief do worker, campo a campo
- Brief completo na primeira vez
- Tamanho da fatia
- Conferência do relatório (passo 5 do fluxo): escopo, skills lidas, testes de aceite intactos, `DONE_WITH_CONCERNS`

## Despacho (passo 4 do fluxo)

Antes do primeiro brief ao `worker`, pergunte por modal se a suíte completa de testes (ou comando
que a inclua: `pnpm check`, e2e, testes mobile) pode rodar no fim das fatias, dizendo o escopo, o
motivo e o tempo estimado. A resposta vale para a entrega e vai em cada brief ("Suíte completa:
autorizada" ou "não autorizada"). No modo noite vale a autorização da fila; sem ela, a suíte vira
pendência em `docs/noite.md`.

Cada fatia em área segura vai para um `worker` com o brief abaixo; fatias que não tocam os mesmos
arquivos vão em paralelo, numa mensagem só. **Escopo fechado:** pedido novo com o worker rodando
vira a próxima fatia, não `SendMessage`.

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
- **Skills:** as da tabela de "Skills por tipo de fatia" (`references/sessoes.md`), com caminho e
  seção ("ler `~/.claude/skills/fundamentos-de-design/cor.md` § status"). Ele cita no relatório o
  que leu. Na `tdd`, a fronteira de teste é a do plano; na `diagnosing-bugs`, ele para na fase 2.
- **Testes de aceite:** os casos da spec que a fatia cobre, copiados como estão. Ele escreve
  esses testes primeiro e mostra o vermelho. Depois do vermelho, esses testes ficam
  **congelados**: ele não muda asserção, entrada nem resultado esperado, não apaga caso e não
  marca `skip`/`only`/`todo`. Achou que o teste está errado: devolve `NEEDS_CONTEXT`.
- **Pronto quando:** testes que devem existir e passar, e os comandos de verificação.
- **Suíte completa:** "autorizada" ou "não autorizada", conforme o modal do passo 4 do fluxo.
- **Devolva:** status (`DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, `BLOCKED`), arquivos
  tocados com o `git diff --stat`, vermelho e verde observados, comandos rodados, dúvidas.
- **Commit:** sim ou não (padrão: não), com o trailer `Co-Authored-By: Claude <noreply@anthropic.com>`.

## Brief completo na primeira vez

`SendMessage` é para responder dúvida que ele levantou e para pedido de parada, não para
completar o brief nem acrescentar escopo (cada reenvio relê o contexto inteiro dele). Trabalho
novo não retoma agente: abra um agente novo com o relatório anterior no brief (retomar reexecuta
a transcrição e reinjeta as skills pré-carregadas).

**O brief copia o trecho** da spec, do plano ou do PRD (com o código e a cláusula); worker e
explorer não leem esses documentos inteiros e, se precisarem de mais, buscam a seção por `grep`.

## Tamanho da fatia

Mediana de 23 chamadas; acima de ~40 o worker para e devolve. Quebre antes de despachar. No
plano, cada fatia traz a estimativa de chamadas (arquivos a ler e a editar, testes, portões);
estimativa acima de ~25 → quebre a fatia. Medição de 19–26/10: p90 de 54 chamadas e 22 workers
acima de 40.

## Conferência do relatório (passo 5 do fluxo)

Você abre o diff do worker e confere vermelho e verde, e mais quatro coisas antes de aceitar:

- **Escopo:** o `git diff --stat` contra os arquivos do brief, a lista do que não tocar e o
  teto. Arquivo fora da lista ou teto estourado → volta.
- **Skills lidas:** o relatório cita a seção que o campo "Skills:" pediu.
- **Testes de aceite intactos:** cada caso do brief está no arquivo de teste com a mesma
  entrada e o mesmo resultado esperado, e nenhum ficou de fora ou ganhou `skip`/`only`/`todo`
  (`grep` no arquivo). Teste afrouxado para passar → volta, mesmo com tudo verde.
- **Ressalvas de `DONE_WITH_CONCERNS`:** confira cada uma você mesmo, rodando o comando e lendo
  a saída. Ressalva explicada e inofensiva fica registrada no plano com a explicação; a que você
  não consegue explicar volta ao `worker` como correção. Nenhuma ressalva sem explicação entra
  em PR/MR.

Brief ruim gera código ruim: corrija o brief e despache de novo, não remende à mão. Mudança de
UI: revisão visual (`references/revisoes.md`).
