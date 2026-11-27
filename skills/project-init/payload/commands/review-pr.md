---
description: Roteiro do fim da tarefa — revisão final do PR (pr-reviewer + lentes da matriz) sobre o diff consolidado, achados por gravidade com loop de correção, corpo no padrão, selos por revisor e abertura do PR
---

Quando o usuário invocar `/review-pr` (opcionalmente com número de PR ou branch), rode o roteiro inteiro do fim da tarefa, do diff ao link do PR: a revisão final pelo risco (`pr-reviewer` em alto risco, `reviewer-opus` no resto), mais as lentes especializadas da matriz, todos em paralelo, **uma única vez** sobre o diff consolidado.

Quem revisa o quê:

- **Revisão final, escolhida pelo risco do diff** (uma só, nunca as duas no mesmo PR; na dúvida, é alto risco):
  - **Alto risco → `pr-reviewer`** (agente global, Fable, recurso escasso): o diff toca área sensível (auth, permissão, segredo, banco, dependência, CI/deploy, o portão de PR), regra de negócio, ou cálculo, contagem ou classificação de dado. Selo `revisado-por-fable`, linha `- PR reviewer (Fable): **…**`.
  - **Risco comum → `reviewer-opus`** (agente global, Opus): UI comum, docs, processo, refatoração sem mudança de regra. Selo `revisado-por-opus`, linha `- PR reviewer (Opus): **…**`.
  - Os dois leem o diff consolidado, rodam os portões, tentam quebrar e conferem a spec e os testes de aceite item a item, nos dois eixos (**Padrões** e **Spec**). É dela o veredito que vai para a seção `## Revisão`. Nova revisão depois de corrigir achado é do revisor do caminho daquela área (`reviewer-sonnet` ou `reviewer-opus`), só do trecho corrigido.
- **Lentes especializadas** (lista abaixo) entram **só quando o diff toca a área delas**, conforme a matriz. Não substituem a revisão final.
- **Revisão visual é da sessão principal**: nenhum revisor vê a tela. Em mudança de UI, abra o dev server, tire o screenshot e confira contra a prancha aprovada e o design system antes de despachar.

A decisão de merge é **do responsável**. Este comando produz o material e abre o PR; **nunca** põe o rótulo `revisado-por-humano`{{#gitlab}}, não aprova o MR (`glab mr approve` é dele){{/gitlab}} e não faz merge de PR importante.

É **manual**: não roda em CI e custa tokens. Rode **antes** de abrir o PR: onde há auto-merge, o merge sai assim que o CI fica verde, e review depois do merge não bloqueia nada. Em PR já aberto (seu ou de outra pessoa), pule para o passo 3 e não abra nada; comentário no PR só se o responsável pedir.

Os briefs aos subagentes são em **inglês** (gasta menos token; o relatório volta em inglês). O que vai ao responsável, ao PR e aos docs do projeto fica em português.

## 1. Forja, base e diff

{{#github}}
- Argumento é número de PR (ex.: `42`) → `gh pr view <n> --json number,baseRefName,headRefName,title` para pegar as refs; diff com `gh pr diff <n>`.
{{/github}}
{{#gitlab}}
- Argumento é número de MR (ex.: `42`) → `glab mr view <n> -F json | jq '{iid, target_branch, source_branch, title}'` para pegar as refs; diff com `glab mr diff <n>`.
{{/gitlab}}
- Argumento é nome de branch → diff contra `{{BASE_BRANCH}}`, ou base explícita se o usuário der. Sem argumento → branch atual contra `{{BASE_BRANCH}}`.
- A base é a branch de integração (`{{BASE_BRANCH}}`); PR com base na `{{MAIN_BRANCH}}` só se o projeto documentar esse fluxo.

```bash
git remote get-url origin
git fetch origin {{BASE_BRANCH}}
git diff --name-only origin/{{BASE_BRANCH}}...HEAD
```

Declare a base e o head resolvidos antes de seguir. Diff enorme (>500 linhas mudadas): a fatia não era fatia; avise e proponha quebrar antes de revisar. Diff **só de doc comum** (`*.md` fora de regra, spec, ADR, plano e `CLAUDE.md`/`AGENTS.md`; imagens): a revisão final é dispensada (veredito **dispensado**). Doc de regra, spec ou ADR não é doc comum: revisa.

## 2. Pré-condições (você confere, não o revisor)

- Portões do projeto verdes, rodados por você agora (lint, typecheck, testes, build).
- Spec aprovada pelo responsável e cada teste de aceite dela existindo como teste.
- Mudança de tela: revisão visual feita por você.
- Achados do `reviewer-sonnet` e do `reviewer-opus` no caminho já resolvidos.

Falhou alguma? Resolva antes: a revisão final não é rede de segurança para portão vermelho.

## 3. Decidir as lentes e despachar em paralelo

Leia a matriz **path → lentes** em `docs/agents/agent-workflow.md` § Pre-PR review matrix. Ela é a fonte de verdade: se a matriz e este comando divergirem, a matriz ganha. Cruze os paths tocados e tome a **união** das lentes requeridas (mix de paths → união, nunca interseção). Declare quais vai rodar e por qual linha da matriz. Matriz com `nenhuma` lente (só doc, config de tooling): só a revisão final (ou `dispensado` se for só doc comum; config de tooling o hook de PR trata como importante).

Lentes disponíveis neste projeto:

{{REVIEWERS_LIST}}

Use a Task tool com **uma única mensagem contendo todas as invocações**, para rodarem concorrentes. Brief completo (eles não veem a conversa), em inglês:

- **Where:** absolute path of the worktree and the diff command (`git diff origin/{{BASE_BRANCH}}...HEAD`{{#github}}, or `gh pr diff N`{{/github}}{{#gitlab}}, or `glab mr diff N`{{/gitlab}}).
- **Standards axis:** does the code follow the traps and conventions in `CLAUDE.md`/`AGENTS.md`, the sensitive areas in `.claude/time-de-agentes.json` and the design system? **A broken project lock is always critical.**
- **Spec axis** (final reviewer only): does it match the approved spec (`docs/specs/NNN-*.md`) and PRD item by item? Does every acceptance test exist as a test? Inflated scope is also a finding.
- **Gates:** the project's test, typecheck, lint and build commands, for them to run.
- **Focus:** what you suspect. Number check (hand-computing expected results from the synthetic fixtures) only when the change touches calculation, counting or data classification, naming the fixtures; that check belongs to the `reviewer-opus`, not the `pr-reviewer`.
- **Reply in English**, in the reviewer output template (verdict, summary, spec compliance, findings table with severity and axis, recommendations, verified/suspected/not reviewed, commands run).

## 4. Achados: gravidade e loop de correção automática

Gravidade: **crítico** (quebra comportamento, perde dado, segurança, trava do projeto quebrada, critério da spec não entregue), **alto** (bug provável de borda, teste de aceite faltando, regressão), **médio** (dívida de desenho, teste fraco), **baixo** (acabamento). Trava quebrada é sempre crítico.

Consolide os relatórios numa lista só. **Dedupe** achado que aparece em mais de um revisor (mesmo `arquivo:linha` e descrição equivalente = uma linha, creditando os dois) e ordene por gravidade, não por agente.

Antes de corrigir, leia cada achado: entenda, **confira no código** se é real para este projeto, e só então corrija. Achado errado (sem contexto, quebra outra coisa, contraria decisão do responsável) → responda com a prova, sem corrigir; o responsável decide. Item ambíguo → esclareça antes de mexer em qualquer um.

Loop (**crítico, alto e médio**):

1. Anote o SHA atual (`BASE`).
2. Uma rodada de correção com **a lista inteira** para quem implementou: o `worker` em área segura, você em área sensível. Cada correção vem com um teste que falha antes e passa depois (comando e saída), e a bateria inteira roda de novo: correção que conserta um e quebra outro é o erro mais comum do loop.
3. O revisor do caminho daquela área (`reviewer-sonnet` em risco comum, `reviewer-opus` em área sensível, regra ou cálculo) revisa **só o diff `BASE..HEAD`**: o achado fechou? abriu regressão? Rodada que só mexe em texto você confere por `grep`, sem revisor.
4. Repita até limpar, no máximo **3 voltas**. Pare e traga ao responsável quando: o mesmo achado volta, a correção exige decisão de regra de negócio ou de produto, as 3 voltas acabaram, ou você e o revisor discordam com prova dos dois lados.

**Baixo não entra no loop**: vira recomendação no corpo (corrija na hora só se for barato e estiver no escopo). Nunca rode a revisão final de novo no mesmo PR. Os achados são repassados ao responsável como vieram, sem amaciar.

## 5. Corpo no padrão

Use `.github/pull_request_template.md` (oito seções, nesta ordem): Contexto, O que mudou, Como testar, Evidências (o vermelho antes do verde de cada fatia e a saída dos portões), Riscos e rollback, Fora do escopo, Revisão e Checklist. Escrito para quem não acompanhou o trabalho. Na Revisão, o **resumo** traduzido da saída do revisor:

- a linha `- PR reviewer (Fable): **<veredito>**` (troque o nome por `Opus` quando a revisão final foi do `reviewer-opus`) com **um** valor em negrito (`aprovado`, `aprovado com ajustes`, `bloqueado`, `dispensado`); `bloqueado` só abre como rascunho;
- **O que mudou / onde / por quê**: uma linha cada;
- **Achados**: tabela com gravidade, eixo (Padrões ou Spec), `arquivo:linha`, o problema e o que foi feito (corrigido na volta N, com o teste; ou justificado);
- **Recomendações**: os baixos que ficaram, com a sugestão;
- **Correção automática**: quantas rodadas e, se parou antes de limpar, por quê;
- a linha da revisão humana, quando o PR é importante.

Termina com "Desenvolvido com apoio do Claude Code." Salve o corpo num arquivo.

## 6. Subir, abrir e pôr os selos

{{#github}}
```bash
git push -u origin <tipo>/<assunto>
gh pr create --base {{BASE_BRANCH}} --title "<conventional commit>" --body-file <arquivo>
```
{{/github}}
{{#gitlab}}
```bash
git push -u origin <tipo>/<assunto>
glab mr create --target-branch {{BASE_BRANCH}} --title "<conventional commit>" --description "$(cat <arquivo>)"
```
{{/gitlab}}

O hook global `pr-revisao.sh` nega a abertura sem as seções ou sem o veredito, e nega push direto em branch protegida. Negou? Corrija o que ele disse; nunca contorne.

**Selos por revisor**, postos pela sessão principal logo depois de abrir (os revisores são só leitura). Cada selo diz quem revisou; **nenhum libera merge**.

| Selo | Quando |
|---|---|
| `revisado-por-fable` | veredito do `pr-reviewer` **aprovado**, ou **aprovado com ajustes** com todo achado crítico, alto e médio fechado no loop (baixo não bloqueia) |
| `revisado-por-opus` | revisões do `reviewer-opus` (fatias, loop e a revisão final de risco comum) fechadas, sem achado crítico, alto ou médio aberto |
| `revisado-por-sonnet` | revisões do `reviewer-sonnet` (fatias e rodadas de correção) fechadas, sem achado crítico, alto ou médio aberto |
| `revisado-por-codex` | só quando o revisor adversário estiver ligado (ver abaixo) |

{{#github}}
```bash
gh label create revisado-por-fable --color 1D76DB --description "pr-reviewer (Fable) aprovou o diff" 2>/dev/null
gh label create revisado-por-opus --color 5319E7 --description "reviewer-opus fechou as revisões" 2>/dev/null
gh label create revisado-por-sonnet --color FBCA04 --description "reviewer-sonnet fechou as revisões" 2>/dev/null
gh pr edit <n> --add-label revisado-por-fable   # e/ou revisado-por-opus, revisado-por-sonnet
```
{{/github}}
{{#gitlab}}
```bash
glab label create --name revisado-por-fable --color '#1D76DB' --description 'pr-reviewer (Fable) aprovou o diff' 2>/dev/null
glab label create --name revisado-por-opus --color '#5319E7' --description 'reviewer-opus fechou as revisões' 2>/dev/null
glab label create --name revisado-por-sonnet --color '#FBCA04' --description 'reviewer-sonnet fechou as revisões' 2>/dev/null
glab mr update <n> --label revisado-por-fable   # e/ou revisado-por-opus, revisado-por-sonnet
```
{{/gitlab}}

Os rótulos já deveriam existir (criados no `SETUP-CHECKLIST.md`); o `create` acima só garante. O rótulo `revisado-por-humano` **não** é seu: só o responsável o cria e o põe, depois do último commit (o hook nega a qualquer agente).

## 7. Entregar

Depois de abrir e pôr os selos, **comente no PR** a lista de **Mudanças na forja**: tudo o que mudou no {{#github}}GitHub{{/github}}{{#gitlab}}GitLab{{/gitlab}} nesta entrega (branch criada ou apagada, PR aberto, fechado ou com a base trocada, rótulo criado ou posto, proteção ou variável alterada), uma linha cada, com o link. Não vai no corpo: os selos entram depois dele, então uma seção no corpo nasceria incompleta. Salve a lista num arquivo e poste com {{#github}}`gh pr comment <n> --body-file <arquivo>`{{/github}}{{#gitlab}}`glab mr note <n> -m "$(cat <arquivo>)"`{{/gitlab}}.

Mande então o link ao responsável com o resumo da revisão (o mesmo do corpo, curto), os achados abertos e **a mesma lista de Mudanças na forja** no relatório.

**"Posso mergear?"**: confira, não presuma. O rótulo `revisado-por-humano` existe e é posterior ao último commit (o hook faz essa conta no merge); CI verde; nenhum achado crítico, alto ou médio aberto. Sem o rótulo, a resposta é "falta a sua revisão", com o link.

## 8. Perguntar antes de postar

Se o responsável pediu comentário no PR, mostre o consolidado e pergunte:

> Postar os achados como comentário no PR? (sim / não / selecionar)
>
{{#github}}
> - `sim` → cada achado crítico/alto vira comentário inline via `gh api`
{{/github}}
{{#gitlab}}
> - `sim` → cada achado crítico/alto vira discussão no MR via `glab api`
{{/gitlab}}
> - `não` → fica local, você copia o que quiser
> - `selecionar` → você escolhe quais achados postar

{{#github}}
Com `sim` ou `selecionar`, poste inline via `gh api repos/{owner}/{repo}/pulls/<n>/comments` (ancorado em arquivo + linha) ou geral via `gh pr comment <n>` para achado sem linha.
{{/github}}
{{#gitlab}}
Com `sim` ou `selecionar`, poste cada achado como discussão via `glab api -X POST projects/:id/merge_requests/<n>/discussions -f body='<achado>'` (para ancorar em arquivo + linha, acrescente os campos `position[...]` da API de discussões do GitLab) ou, para achado sem linha, como nota geral via `glab mr note <n> -m '<achado>'`.
{{/gitlab}}

**Nunca poste comentário sem confirmação explícita**: revisor erra, e comentário errado em PR alheio custa credibilidade.

## Revisor adversário de outro fornecedor (previsto, desligado)

Encaixe planejado: um revisor de **outro fornecedor** (por exemplo, o Codex CLI, rodando no ambiente do responsável), depois do `pr-reviewer`, sobre o mesmo diff e com o **mesmo formato de saída**, para pegar o ponto cego de um modelo só. Achados dos dois se juntam no mesmo loop; divergência entre os revisores vai ao responsável; com veredito limpo, selo `revisado-por-codex`. **Não rode** até o responsável ligar (instalação, login e o comando exato entram aqui quando ele decidir).

## Anti-padrões

- Tratar o veredito da revisão final como aprovação de merge: a decisão é humana.
- Abrir PR com achado crítico ou alto aberto "para resolver depois" (só como rascunho, bloqueado).
- Rodar a revisão final duas vezes no mesmo PR, ou o `pr-reviewer` junto com o `reviewer-opus` no mesmo diff. Nova revisão de correção é do revisor do caminho daquela área.
- Chamar o Fable (`pr-reviewer`) em PR de risco comum: é recurso escasso, só alto risco.
- Pular a revisão porque "é pequeno" quando toca código, regra, spec ou ADR.
- Pôr o rótulo `revisado-por-humano`{{#gitlab}}, aprovar o próprio MR (`glab mr approve`){{/gitlab}} ou fazer merge com `--admin` ou merge automático.
- Amaciar ou rebaixar a gravidade de um achado ao repassá-lo.

## Quando travar

- **Hook negou o push por não conseguir conferir a forja:** {{#github}}`gh auth status`{{/github}}{{#gitlab}}`glab auth status` (o `glab` precisa estar instalado e logado){{/gitlab}}. Não troque de remoto por conta própria: peça ao responsável.
- **Revisor final sem dados para rodar portões** (sem rede, sem dependências): diga no corpo o que não foi verificado, em vez de presumir verde.
