# Spec (referência da time-de-agentes)

Índice:

- Passos 1 a 7: contexto, sincronia, grilling, quem escreve, lote, quem aplica, aprovação
- Testes de aceite
- Padrão do texto (`write-spec`)
- Dispensa de spec
- Brief do `spec-writer`

Regra geral de spec em `~/.claude/CLAUDE.md`, § Spec antes do código.

## Passos

1. **Contexto e tamanho.** Veja arquivos, docs, commits e issues. Pedido com subsistemas
   independentes vira várias specs. Spec que passaria de ~25 KB (cerca de 6 mil tokens; vale o
   tamanho, não as linhas) ou ~10 regras de cálculo se quebra em partes (`008-1-nome.md`,
   `008-2-nome.md`), com a ordem no topo. Ao receber, confira com `wc -c`.
2. **Sincronia local × remoto.** `git fetch origin`; compare cada doc que vai ser tocado com a
   base remota (`git log HEAD..origin/<base> -- <doc>`) e com as outras worktrees e PR/MR
   abertos; compare as issues da forja com o que a spec cita. Divergiu → alinhe antes.
3. **Grilling por modal.** Subagente não fala com o responsável: quem pergunta é você, com
   `AskUserQuestion`, uma decisão por pergunta, exemplo concreto e a recomendação primeiro.
   Percorra cada ramo até não sobrar decisão presumida (skill `grilling`).
4. **Quem escreve:** spec de regra de negócio, cálculo ou modelo de dados → `spec-writer`
   (Fable), com o brief abaixo. Spec de tela, UI ou processo → você. Na dúvida, é sua (o Fable
   é escasso); spec sua que passa a tocar regra ou dado vai para o `spec-writer`.
5. **Respostas em lote.** Perguntas abertas que o `spec-writer` devolver vão ao responsável por
   modal, todas de uma vez; junte também as que vierem de outras pessoas (ex.: o Líder) antes de
   mexer no texto. Uma rodada por lote, nunca uma por resposta.
6. **Quem aplica a resposta:** se o responsável escolheu uma opção que a spec já descreve
   (aceitou a recomendação, escolheu entre as alternativas, tirou uma regra), **você** aplica no
   texto (ou o `redator`, com você conferindo o diff), com poucos `Edit`, ajustando os testes de
   aceite que a escolha muda. Só volta ao `spec-writer` (um agente novo, com o lote inteiro no
   brief) a resposta que cria regra nova, muda uma conta ou pede casos de teste com conta nova.
7. **O responsável lê e aprova.** Sem revisor por agente: se precisar, ele pede mudança, e a
   mudança segue o item 6. A spec fica local até a aprovação e sobe num PR/MR só de doc.
   Aprovada a spec, grave o handoff e peça o `/clear` antes do plano e do código.

## Testes de aceite

Toda spec traz **testes de aceite**: dado de entrada exato, ação e resultado esperado exato (e a
conta, quando calcula). Eles vão copiados no brief do worker. Quem escreveu a spec não implementa.

## Padrão do texto

Skill `write-spec` (profundidade pelo risco, confirmado × inferido × pendente, auditoria antes de
entregar), que você segue e o `spec-writer` pré-carrega. Lacuna de spec que aparecer depois
(correção do responsável, `NEEDS_CONTEXT` do worker, achado de revisor que vem da spec) vira uma
linha no `feedback.md` dela; regra nova só pelo modo aprender, com o ok do responsável.

## Dispensa de spec

Correção trivial (texto, typo, lint) e ajuste pequeno de UI sem regra nem dado novo; seguem só
com os critérios de aceite na primeira mensagem.

## Brief do `spec-writer`

De uma vez: onde (caminho absoluto da worktree e arquivo de destino), pedido literal (copiado),
o que já foi decidido (respostas do grilling e decisões existentes, cada código com uma
cláusula), terreno (mapa do `explorer` com `arquivo:linha` e os trechos de código que a regra
usa, copiados, para ele não abrir os arquivos), o que ainda está aberto, resultado da sincronia,
e o que devolver (caminho, perguntas abertas com recomendação, suposições). Lembre o teto: ~25 KB
por arquivo e ~30 chamadas.
