# Revisões, pre-mortem e advisor (referência da time-de-agentes)

Índice:

- Regras gerais de revisão
- `code-reviewer` no meio (alto risco com 2+ fatias)
- Revisão final
- Brief do `code-reviewer` no meio
- Revisão visual
- Pre-mortem (só alto risco)
- Advisor e `advisor-opus`

## Regras gerais de revisão

No máximo duas revisões por entrega (`~/.claude/CLAUDE.md`, § Revisão: no máximo duas por
entrega). PR/MR comum com código: só a final, pela skill `pr-reviewer`. PR/MR de alto risco: a
final, mais o `code-reviewer` no meio se a entrega tem 2+ fatias. Não existe revisão de spec, de
doc, de fatia isolada nem nova rodada depois de correção. PR/MR sem código não passa por agente
revisor: quem aprova é o responsável.

## `code-reviewer` no meio (só entrega de alto risco com 2+ fatias)

Uma vez, sobre `git diff <BASE>...HEAD` da entrega inteira, depois da última fatia e antes da
revisão final da skill `pr-reviewer`. Entrega comum não tem revisão no meio: a final já é dele.
Achado crítico, alto ou médio: confira no código se é real (o de confiança média, pela premissa
que o revisor declarou; o que veio sem `arquivo:linha` e prova volta como suspeita), mande a lista
inteira ao `worker` (você em área sensível) para corrigir com um teste por achado e os testes da
área rodando (e a suíte completa, se autorizada no passo 4 do fluxo), e confira você pelo diff.
Não há segunda rodada de revisor. Achado errado → responda com a prova; o responsável decide.
Baixo vira recomendação.

## Revisão final

Uma vez, pela skill `pr-reviewer` (o `code-reviewer` no Fable com esforço médio em alto risco, no
Opus no resto), de preferência numa sessão nova, aberta pelo responsável (`/pr-reviewer <branch>`),
para o revisor julgar pelo código e não pela narrativa de quem implementou; roteiro na skill
`review-pr`, passo 3. Na dúvida sobre o risco, é alto. O brief da final é o da `pr-reviewer`
(`rubrica.md`), sem o seu resumo nem as suas suspeitas. Depois das correções, o
`revisor-seguranca` roda uma vez.

## Brief do `code-reviewer` no meio

De uma vez: onde (worktree e comando do diff), spec e critérios, travas do projeto que o diff
pode violar, portões (teste, typecheck, lint, build), foco (o que você suspeita), conferência de
números só quando a mudança mexe em cálculo, contagem ou classificação de dado (diga as
fixtures), e se o `code-reviewer` já passou. Aponte trechos (`arquivo:linha`, seção), nunca "leia
o PRD inteiro". Não peça relatório mais longo que o teto do agente.

## Revisão visual

É sua: o revisor lê código, não vê a tela. Em mudança de UI, abra o dev server, tire o
screenshot e confira contra a spec (e a prancha, se houver), o design system do projeto e o
checklist da `fundamentos-de-design` (`SKILL.md`, § Checklist de revisão; o que só se vê com
captura de tela ou gravação está em `movimento.md`, "Precisa de captura de tela ou gravação":
agrupamento, ritmo, alinhamento óptico, sombra, zoom de 200 %, modo escuro) antes da revisão
final. Em cada tela conferida: a página é a certa (título ou rota), não está em branco, não tem
overlay de erro do framework, o console não tem erro novo, e uma interação (clique, envio de
formulário) muda o estado como a spec diz, conferido depois da ação. O que não deu para ver no
navegador é dito como não verificado. Prancha só em redesenho grande (tela nova ou layout de
página inteira); mudança visual menor não tem prancha.

## Pre-mortem (só alto risco)

Feito por você, por escrito no plano, antes do primeiro despacho; não é agente nem revisão.

1. **Escreva de 3 a 5 frases "A fatia N falhou porque <causa concreta>"**, cada uma ligada a uma
   tarefa, uma premissa, uma dependência ou um caso de borda do plano. "Pode dar problema" não
   conta: diga a entrada e o efeito.
2. **Ordene por probabilidade × estrago** e trate as três primeiras: cada uma vira um teste no
   plano, uma trava no brief ou uma pergunta ao responsável (premissa de regra não se presume).
3. **Decisão completa:** nenhuma escolha de projeto fica para o worker (formato de dado, nome e
   forma de contrato, onde mora a regra, o que fazer no erro). Achou uma, decida no plano ou
   pergunte por modal.

As causas tratadas e o que cada uma virou ficam no plano, numa lista curta.

## Advisor e `advisor-opus`

A ferramenta `advisor` vem desligada (27/11): o `settings.json` não fixa `advisorModel`, e o
responsável liga na hora, escolhendo o modelo. Desligada, a sessão segue sem ela e não a pede.
Ligada, relê a conversa inteira a cada chamada (até ~400 mil tokens) e, na sessão principal,
entra uma vez por entrega com `worker`: depois do plano e dos critérios de aceite, antes do
primeiro brief ao `worker`, para conferir a abordagem e o corte das fatias. Entrega de uma fatia
só, de tela ou ajuste pequeno, dispensa. Fora desse ponto não se chama: nem para se orientar,
nem em pergunta, spec, doc ou processo, nem no "pronto", porque a revisão final já é o portão.
Uma chamada a mais só se o plano mudar de rumo no meio da entrega ou se o responsável pedir. Não
dá para tirar a ferramenta de um agente só (o `disallowedTools` não a reconhece; teste de
18/11): o `spec-writer` e o `code-reviewer` a recebem, mas o prompt deles proíbe a chamada. No
modo noite vale a autorização `advisor_fable` da fila.

O agente `advisor-opus` (outro, no Opus, só leitura) só entra em tarefa muito longa, de várias
etapas, que não termina em PR/MR (a revisão final já é o portão), ou quando o responsável pedir.
