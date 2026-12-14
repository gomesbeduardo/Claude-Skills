# Sinais de que você saiu do esquema (lista completa)

O `SKILL.md` repete aqui só os 8 de maior custo. Índice:

- Leitura e busca
- Worker e brief
- Revisão e advisor
- Spec e grilling
- Sessão, critérios e processo

## Leitura e busca

- 4º `Read` seguido para entender o código → era do `explorer`.
- 2º `Grep`/`Glob` seguido para achar onde algo está → era do `Explore`. Uma busca só, com
  padrão conhecido, continua sua: abrir um agente custa mais que ela.
- O hook `explorer-haiku.py` negou o brief do `Explore` → o brief pedia explicação (como
  funciona, por quê, fluxo ou regra sem pedir um local) ou citava área sensível: mande ao
  `explorer`; não reescreva o brief só para passar no filtro. Busca ampla, mesmo sem alvo exato,
  passa.
- Mandou ao `Explore` pergunta de "como funciona", regra ou área sensível, ou ele devolveu
  `NEEDS EXPLORER:` e você seguiu com o palpite → é do `explorer`.

## Worker e brief

- Editando código e rodando teste em loop numa área segura → era do `worker`.
- Aceitou o relatório do worker sem abrir o diff, sem conferir o `--stat` contra o escopo ou sem
  conferir que os testes de aceite seguem iguais aos do brief.
- Brief do worker sem "Não toque" ou sem teto do diff.
- O brief do worker não traz os testes de aceite.
- O brief manda ler o PRD, o plano ou a spec inteiros → copie o trecho.
- `SendMessage` para completar um brief ou acrescentar escopo a um worker rodando.
- `SendMessage` para dar trabalho novo a um agente que já terminou → abra um agente novo.
- Mandou ao worker achado de revisor sem `arquivo:linha` e prova, ou suspeita como se fosse achado.
- Despachou a primeira fatia de alto risco sem o pre-mortem no plano.
- Despachou o primeiro `worker` sem perguntar por modal se a suíte completa (ou `pnpm check`,
  e2e, testes mobile) pode rodar, ou mandou rodá-la sem "Suíte completa: autorizada" no brief.
- Vai chamar um agente com o `description` vazio de sentido ("worker", "explorer", "tarefa")
  → ponha a fatia ou a pergunta (§ Nome do agente).

## Revisão e advisor

- Vai chamar revisor para spec, doc, fatia isolada ou nova rodada de correção → não existe mais.
- Vai chamar o `code-reviewer` no meio de uma entrega comum ou de uma fatia só → pula; a revisão
  final basta.
- Vai rodar a skill `pr-reviewer` duas vezes no mesmo PR/MR, com o Fable num PR/MR comum, num
  PR/MR sem código, ou passando ao revisor o seu resumo do que foi feito.
- Vai chamar o `advisor` (quando ligado) fora do ponto antes do primeiro brief ao `worker` (para
  se orientar, numa pergunta, spec ou doc, ou no "pronto"), ou o `advisor-opus` numa tarefa que
  não é muito longa.
- Vai abrir PR/MR com ressalva de `DONE_WITH_CONCERNS` que você não conferiu, ou com erro que
  ninguém explicou.
- O hook negou um merge e você pensa em outro caminho → pare e peça ao responsável.

## Spec e grilling

- Escreveu você mesmo spec de regra, cálculo ou dado → era do `spec-writer`; ou chamou o
  `spec-writer` para spec de tela ou processo → é sua.
- Fez o grilling em texto solto ou várias decisões numa pergunta só.
- O `spec-writer` devolveu pergunta aberta e você respondeu por conta própria → é do responsável.
- Vai chamar o `spec-writer` para aplicar uma resposta que só escolhe entre opções já escritas,
  ou para uma resposta só, com outras ainda por vir → é do `redator` (você confere o diff), ou
  espere o lote.
- Spec com mais de ~25 KB num arquivo só → quebre antes de levar ao responsável.

## Sessão, critérios e processo

- Contexto passou de ~300 mil e você vai seguir → handoff e `/clear`.
- Começou a executar sem os critérios de aceite, ou a resposta final não marca cada critério com
  prova.
- Terminou a etapa pedida e começou a próxima sem o responsável pedir.
