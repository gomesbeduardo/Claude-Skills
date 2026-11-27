# Fluxo de trabalho

Como uma tarefa de desenvolvimento anda, do pedido ao PR/MR. A regra completa está em
`CLAUDE.md` e na skill [`time-de-agentes`](../skills/time-de-agentes/SKILL.md); este documento é o
resumo para consulta. Voltar ao [README](../README.md).

## Papéis

| Quem | Modelo | Faz |
|---|---|---|
| Sessão principal | Opus | Pergunta, planeja, decide, confere o diff de cada worker, faz a revisão visual. Só escreve código em área sensível, com o meu ok para o caso. |
| `explorer` | Sonnet | Leitura ampla do código, devolve um mapa curto. |
| `researcher` | Sonnet | Documentação externa e API de biblioteca, com link. |
| `worker` | Sonnet | O único que escreve código: uma fatia por vez, com TDD. |
| `spec-writer` | Fable | Spec e ADR de regra de negócio, cálculo ou modelo de dados. |
| `code-reviewer` | Opus ou Fable | Revisão de código, no máximo uma por entrega (duas em alto risco). |

O Fable tem limite semanal e entra só em alto risco: regra de negócio, cálculo, dado ou área
sensível. Detalhe de cada agente em [agentes.md](agentes.md).

## Passo a passo de uma tarefa

1. **Issues abertas.** Antes de trabalho novo, a sessão lista as issues do repo e encaixa as que
   tratam do mesmo assunto. A issue encaixada entra nos critérios e o PR/MR a fecha.
2. **Critérios de aceite** na primeira mensagem: checklist binário, cada item com o jeito de
   verificar (comando, teste, observação de tela), mais o que fica fora do escopo. Cada prova diz
   o seu limite: teste com serviço simulado ou só o build não marca critério como atendido.
3. **Mapa do terreno** pelo `explorer`, em paralelo com o `researcher` se houver dúvida de API.
4. **Spec**, quando muda comportamento ou tela, em `docs/specs/NNN-nome.md`. As decisões são
   perguntadas por modal, uma por pergunta, com a recomendação primeiro. Quem escreve: o
   `spec-writer` em regra, cálculo ou dado; a sessão principal em tela, UI ou processo. Não há
   revisor de spec: eu aprovo antes de qualquer código. Correção trivial e ajuste pequeno
   dispensam spec. Padrão do texto: skill [`write-spec`](../skills/write-spec/SKILL.md).
5. **Plano** com uma tarefa por fatia (arquivos, o que não tocar, teto do diff, passos de TDD e
   estimativa de chamadas). Em alto risco, o plano passa por um pre-mortem escrito. Se eu tiver
   ligado a ferramenta `advisor` nesta sessão (ela vem desligada), é aqui, e só aqui, que a
   sessão a chama.
6. **Autorização da suíte completa**, por modal, antes do primeiro brief ao `worker`. A resposta
   vai em cada brief ("Suíte completa: autorizada" ou "não autorizada"). Autorizada, o worker a
   roda no fim da fatia.
7. **Fatias** com o `worker`: teste que falha pela razão certa, código mínimo, verde. Os testes de
   aceite ficam congelados depois do vermelho. O worker escreve seguindo a skill
   [`principios-de-codigo`](../skills/principios-de-codigo/SKILL.md).
8. **Conferência** pela sessão principal: o `git diff --stat` contra o escopo e o teto, os testes
   de aceite intactos e cada ressalva de `DONE_WITH_CONCERNS` explicada. Ressalva sem explicação
   não entra em PR/MR. Em mudança de tela, a sessão principal abre o navegador e confere a página,
   o console e uma interação.
9. **Portões** do projeto: lint, typecheck, teste e build.
10. **Revisão final** pela skill [`pr-reviewer`](../skills/pr-reviewer/SKILL.md), de preferência
    numa sessão nova (`/pr-reviewer <branch>`), e abertura do PR/MR pela skill
    [`review-pr`](../skills/review-pr/SKILL.md).

## Revisões: no máximo duas por entrega

| Entrega | Revisões |
|---|---|
| PR/MR comum com código (tela, UI, refatoração sem regra) | Uma: a final, do `code-reviewer` no Opus. |
| PR/MR de alto risco | A final, do `code-reviewer` no Fable. Com 2 ou mais fatias, antes dela uma do `code-reviewer` no Opus sobre o diff inteiro. |
| PR/MR sem código (doc, spec, ADR, processo) | Nenhum agente revisor; eu aprovo. |

Achado crítico, alto ou médio é corrigido por quem implementou, com um teste por achado, e a
sessão principal confere pelo diff. Não há nova rodada de revisão depois da correção. Achado baixo
vira recomendação.

## Merge

O Claude nunca faz merge de PR importante sozinho: o hook de PR exige o rótulo
`revisado-por-humano`, que só eu ponho. O Claude também nunca aprova o próprio MR.

## Sessões

- Teto de cerca de 350 mil tokens de contexto por sessão. O hook `auto-handoff.sh` avisa; aí a
  sessão grava o handoff no arquivo de estado do projeto e pede o `/clear`.
- No máximo duas sessões de desenvolvimento por projeto (em geral back e UI) e uma de ajustes e
  processo, coordenadas pelo arquivo de estado, não por mensagem.

## Modo noite

Para tarefas que podem rodar sem supervisão. De dia, `/modo-noite preparar` monta a fila em
`docs/noite-fila.json`, com as autorizações de cada tarefa (push, PR/MR, suíte completa). À noite,
o comando `noite` no terminal abre uma sessão nova por tarefa. A sessão da noite não pergunta nem
espera: o que depende de mim vira pendência em `docs/noite.md`, com exemplo e recomendação, e eu
respondo no dia seguinte. Merge e o rótulo `revisado-por-humano` nunca são autorizados pela fila.
Detalhe em [`skills/modo-noite/SKILL.md`](../skills/modo-noite/SKILL.md).
