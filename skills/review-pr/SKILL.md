---
name: review-pr
description: Use SEMPRE no review final, antes de abrir o PR/MR — e quando o responsável pergunta "revisa o PR", "review antes do PR", "posso mergear?", ou a fatia ficou pronta para PR. Roda a revisão final uma vez sobre o diff consolidado (pr-reviewer/Fable em PR de alto risco, reviewer-opus no resto), nos eixos Padrões e Spec, trata os achados por gravidade, monta o corpo no padrão de empresa e abre o PR/MR para a branch de integração. Não faz merge de PR importante.
---

# review-pr

Atalho do fim da tarefa: um comando faz o roteiro inteiro, do diff ao link do PR/MR. Adaptada
da `review-pr` da landing page da centraleng (`lp_centraleng/.claude/skills/review-pr`), que
rodava a skill `code-review` com dois revisores; aqui é um revisor só, uma vez por PR, escolhido
pelo risco (o Fable é escasso), e o merge é segurado pelo hook `~/.claude/hooks/pr-revisao.sh`.

A decisão de merge é **do responsável**. Esta skill produz o material e abre o PR/MR; nunca
põe o rótulo `revisado-por-humano` nem faz merge de PR importante.

## Quando usar

- A tarefa terminou e falta abrir o PR/MR (passo 8 da skill `time-de-agentes`).
- O responsável pede "revisa o PR", "review antes do PR" ou "posso mergear?".
- PR/MR aberto (seu ou de outra pessoa) que o responsável quer revisado: pule para o passo 3
  com `gh pr diff N` / `glab mr diff N` e não abra nada; comentário no PR só se ele pedir.

## Roteiro

### 1. Forja, base e tamanho do diff

```sh
git remote get-url origin              # github.com → gh; outro host (GitLab) → glab, e PR vira MR
git fetch origin <base>                # base = a branch de integração do projeto (ex.: staging)
git diff --name-only origin/<base>...HEAD
```

- Base nunca é a `main`: a `main` só recebe a promoção da branch de integração, feita pelo
  responsável (salvo projeto que documente outro fluxo).
- **Só doc comum** (`*.md` fora de regra, spec, ADR, plano e `CLAUDE.md`/`AGENTS.md`; imagens)?
  O `pr-reviewer` é dispensado (veredito **dispensado**) — economia de tokens. Doc de regra,
  spec ou ADR **não** é doc comum: revisa.
- Diff enorme: a fatia não era fatia. Proponha quebrar antes de revisar.

### 2. Pré-condições (você confere, não o revisor)

- Portões do projeto verdes, rodados por você agora (lint, typecheck, testes, build).
- Spec aprovada pelo responsável e cada teste de aceite dela existindo como teste.
- Mudança de tela: revisão visual feita por você (dev server e screenshot contra a prancha e o
  design system).
- Achados dos revisores do caminho (`reviewer-sonnet`, `reviewer-opus`), quando houve, já
  resolvidos.

Falhou alguma? Resolva antes; o revisor final não é rede de segurança para portão vermelho.

### 3. Revisão final, uma vez — revisor pelo risco

- **Alto risco → `pr-reviewer` (Fable):** o diff toca área sensível (auth, permissão, segredo,
  banco, dependência, CI/deploy, o portão de PR), regra de negócio, ou cálculo, contagem ou
  classificação de dado.
- **Risco comum → `reviewer-opus`:** UI comum, docs, processo, refatoração sem mudança de
  regra. Selo `revisado-por-opus`; a linha do veredito diz `PR reviewer (Opus)`.
- Na dúvida, é alto risco. Nunca os dois no mesmo PR.

Brief completo (ele não vê a conversa), pedindo os dois eixos explicitamente:

- **Onde:** worktree (caminho absoluto) e o comando do diff (`git diff origin/<base>...HEAD`,
  ou `gh pr diff N` / `glab mr diff N`).
- **Eixo Padrões:** o código segue as travas e convenções do `CLAUDE.md`/`AGENTS.md`, a área
  sensível do `.claude/time-de-agentes.json` e o design system? **Trava quebrada é sempre
  crítico.**
- **Eixo Spec:** bate com a spec aprovada (`docs/specs/NNN-*.md`) e o PRD item a item? Cada
  teste de aceite existe? Escopo inflado também é achado.
- **Portões:** os comandos do projeto, para ele rodar.
- **Foco:** o que você suspeita; conferência de números só se a mudança mexe em cálculo,
  contagem ou classificação de dado (diga os fixtures).
- **Revisões anteriores:** quais fatias passaram por revisor do caminho e quais não (PR de alto
  risco com 1–2 fatias sem área sensível pula a revisão de fatia — `time-de-agentes` passo 6);
  nas que não passaram, ele é o primeiro olhar.

Esta revisão final é o portão de qualidade da entrega: com ela, o `advisor` (Fable) não roda
antes do "pronto".

### 4. Achados: loop de correção automática (crítico, alto e médio)

Gravidade: **crítico** (quebra comportamento, perde dado, segurança, trava quebrada, critério da
spec não entregue), **alto** (bug provável de borda, teste de aceite faltando, regressão),
**médio** (dívida, teste fraco), **baixo** (acabamento). Definições nos agentes revisores.

Antes de corrigir, leia cada achado como o superpowers manda em *receiving-code-review*:
entenda, **confira no código** se é real para este projeto, e só então corrija. Achado errado
(sem contexto, quebra outra coisa, contraria decisão do responsável) → responda com a prova,
sem corrigir; o responsável decide. Item ambíguo → esclareça antes de mexer em qualquer um.

Loop (crítico, alto e médio):

1. Anote o SHA atual (`BASE`).
2. Uma rodada de correção com **a lista inteira** para quem implementou: `worker` em área
   segura, você em área sensível. Cada correção vem com um teste que falha antes e passa
   depois (comando e saída), e a bateria inteira roda de novo — correção que conserta um e
   quebra outro é o erro mais comum do loop.
3. O revisor do caminho daquela área revisa **só o diff `BASE..HEAD`** (`reviewer-opus` em
   área sensível, regra, cálculo ou portão; `reviewer-sonnet` no resto): o achado fechou? abriu
   regressão? Rodada que só mexe em texto você confere por grep, sem revisor.
4. Repita até limpar, no máximo **3 rodadas**. Pare e leve ao responsável quando: o mesmo
   achado volta, a correção exige decisão de regra de negócio ou de produto, as 3 rodadas
   acabaram, ou você e o revisor discordam com prova dos dois lados.

Baixo **não** entra no loop: vira recomendação no corpo (corrija na hora só se for
barato e estiver no escopo). Nunca rode o `pr-reviewer` de novo no mesmo PR.

O loop compensa mais **na fatia** (passo 6 da `time-de-agentes`: diff pequeno, revisão barata)
e em **falha de CI** (sinal determinístico). Aqui, no fim, ele só fecha o que o `pr-reviewer`
achou.

### 5. Corpo no padrão de empresa

Use o template do projeto (`.github/pull_request_template.md` ou
`.gitlab/merge_request_templates/Default.md`) e `~/.claude/CLAUDE.md` § Commits e PRs:
Contexto, O que mudou, Como testar, Evidências (o vermelho antes do verde de cada fatia e a
saída dos portões), Riscos e rollback, Fora do escopo, Revisão, Checklist. Na Revisão, o **resumo breve** da revisão, traduzido da saída do revisor:

- a linha `- PR reviewer (Fable): **<veredito>**` (ou `(Opus)`, conforme quem fez a revisão final) com **um** valor (aprovado, aprovado com
  ajustes, bloqueado, dispensado);
- **O que mudou / onde / por quê**: uma linha cada;
- **Achados**: tabela com gravidade, eixo (Padrões ou Spec), `arquivo:linha`, o problema e o
  que foi feito (corrigido na rodada N, com o teste; ou justificado);
- **Recomendações**: os baixos que ficaram, com a sugestão;
- **Loop**: quantas rodadas, e se parou antes de limpar, por quê;
- a linha da revisão humana, quando o PR é importante.

Termina com "Desenvolvido com apoio do Claude Code." Grave o corpo num arquivo.

### 6. Subir e abrir

```sh
git push -u origin <tipo>/<assunto>
# GitHub
gh pr create --base <base> --title "<conventional commit>" --body-file <arquivo>
# GitLab
glab mr create --target-branch <base> --title "<conventional commit>" --description "$(cat <arquivo>)"
```

- **Selos por revisor**, logo depois de abrir (`gh pr edit N --add-label <selo>` /
  `glab mr update N --label <selo>`): `revisado-por-fable` com veredito aprovado, ou aprovado
  com ajustes e todos os achados crítico, alto e médio fechados no loop (baixo não impede); `revisado-por-opus` / `revisado-por-sonnet` quando as
  revisões daquele revisor do caminho (fatias e rodadas) terminaram sem crítico, alto ou médio
  aberto;
  `revisado-por-codex` quando o revisor adversário estiver ligado. Selo informa, não libera
  merge.
- O hook nega a abertura sem as seções ou sem o veredito, e nega push direto em branch
  protegida. Negou? Corrija o que ele disse; nunca contorne.

### 7. Entregar

Mande o link ao responsável com o resumo da revisão (o mesmo do corpo, curto) e os achados
abertos. Por último, já com os selos postos, **comente no próprio PR/MR** (`gh pr comment N
--body-file F` / `glab mr note N -m "$(cat F)"`) a lista **Mudanças na forja** — tudo o que mudou
no GitHub ou GitLab nesta entrega: branch criada ou apagada, PR/MR aberto, fechado ou
retargeted, rótulo criado ou posto, proteção ou variável alterada — uma linha cada, com o
link; e repita a lista no relatório ao responsável. PR importante (código, teste,
regra, spec, ADR, deploy, banco, API, ou para a `main`) espera o rótulo `revisado-por-humano`,
que só ele põe, depois do último commit.

**"Posso mergear?"** — confira, não presuma: o rótulo humano existe e é posterior ao último
commit (o hook faz essa conta no merge); CI verde; nenhum achado crítico, alto ou médio aberto. Sem o rótulo,
a resposta é "falta a sua revisão", com o link.

## Revisor adversário de outro fornecedor (previsto, desligado)

Decisão em andamento do responsável: provavelmente o **Codex CLI** (OpenAI), rodando no
ambiente dele, sem nada sair dali. Encaixe planejado: depois do `pr-reviewer`, sobre o mesmo
diff, com o **mesmo formato de saída** (veredito, resumo, tabela de achados com gravidade),
para pegar o ponto cego de um modelo só. Achados dos dois se juntam no mesmo loop; divergência
entre os revisores vai ao responsável; com veredito limpo, selo `revisado-por-codex`. **Não
rode** até o responsável ligar (instalação, login e o comando exato entram aqui).

## Anti-padrões

- ❌ Tratar o veredito do `pr-reviewer` como aprovação de merge: a decisão é humana.
- ❌ Abrir PR com achado crítico ou alto aberto "para resolver depois" (só como rascunho, bloqueado).
- ❌ Rodar o `pr-reviewer` duas vezes no mesmo PR, ou rodá-lo junto com outro revisor no mesmo
  diff. Nova revisão de correção é do revisor do caminho.
- ❌ Pular a revisão porque "é pequeno" quando toca código, regra, spec ou ADR.
- ❌ PR com base na `main`.
- ❌ Pôr o rótulo `revisado-por-humano`, aprovar o próprio PR/MR (`glab mr approve`) ou fazer
  merge com `--admin`/merge automático.

## Quando travar

- **Hook negou o push por não conseguir conferir a forja:** `gh auth status` / `glab auth
  status`; no GitLab, o `glab` precisa estar instalado e logado. Não troque de remoto por conta
  própria: peça ao responsável.
- **`pr-reviewer` sem dados para rodar portões** (sem rede, sem dependências): diga no corpo o
  que não foi verificado, em vez de presumir verde.
