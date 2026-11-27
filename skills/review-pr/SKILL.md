---
name: review-pr
description: Use SEMPRE antes de abrir o PR/MR — e quando o responsável pergunta "revisa o PR", "review antes do PR", "posso mergear?", ou a entrega ficou pronta para PR. Pede a revisão final uma vez pela skill pr-reviewer, de preferência numa sessão nova (o code-reviewer no Fable em PR/MR de alto risco, no Opus no comum com código; sem revisor em PR/MR só de doc, spec ou processo), trata os achados por gravidade, monta o corpo no padrão de empresa e abre o PR/MR para a branch de integração. Não faz merge de PR importante.
---

# review-pr

Um comando faz o roteiro do fim da tarefa, do diff ao link do PR/MR. A decisão de merge é **do
responsável**: esta skill nunca põe o rótulo `revisado-por-humano` nem faz merge de PR importante.

## Quando usar

- A entrega terminou e falta abrir o PR/MR (passo 8 da skill `time-de-agentes`).
- O responsável pede "revisa o PR" ou "posso mergear?".
- PR/MR já aberto que o responsável quer revisado: é a skill `pr-reviewer` direto
  (`/pr-reviewer !N`), sem abrir nada; comentário no PR/MR só pelo modo publicar dela.

## Roteiro

### 1. Forja, base e diff

```sh
git remote get-url origin              # github.com → gh; outro host → glab (skill forja)
git fetch origin <base>                # base = a branch de integração (ex.: staging), nunca a main
git diff --name-only origin/<base>...HEAD
```

- **Sem código** (só `.md` — doc, spec, ADR, plano, `CLAUDE.md` — e imagens): não há revisor
  por agente. Veredito **dispensado**; quem aprova é o responsável. Pule para o passo 5.
- Diff enorme: a entrega não era uma fatia só. Proponha quebrar antes de revisar.

### 2. Pré-condições (você confere)

- Portões do projeto verdes, rodados por você agora (lint, typecheck, testes, build).
- Spec aprovada e cada teste de aceite dela existindo como teste.
- Mudança de tela: revisão visual feita por você (dev server e screenshot contra a spec, a prancha se houver, e o DS).
- Entrega de alto risco com 2+ fatias: o `code-reviewer` (Opus) já passou uma vez e os achados
  crítico, alto e médio dele foram corrigidos e conferidos por você.

### 3. Revisão final, uma vez — skill `pr-reviewer`

A revisão final é da skill `pr-reviewer`, que chama o `code-reviewer` com o modelo do risco (Fable
com esforço médio em alto risco, Opus no comum), verifica cada achado e grava o relatório.

- **Preferência: sessão nova.** Faça o commit de tudo e diga ao responsável: "abra uma sessão nova
  na pasta do projeto e rode `/pr-reviewer <branch>`". Espere ele avisar e leia o veredito e a
  tabela em `$(git rev-parse --path-format=absolute --git-common-dir)/pr-reviewer/<branch>-<head7>.md`
  (a `/` da branch vira `-`). O `head7` tem de
  ser o seu `HEAD`; se não for, a revisão está desatualizada.
- **Se o responsável mandar seguir aqui:** invoque a skill `pr-reviewer` nesta sessão. O brief
  dela leva só o diff, a spec, as regras e os portões, nunca o seu resumo do que foi feito.
- A linha do veredito diz `PR reviewer (Fable)` em alto risco e `PR reviewer (Opus)` no comum.
  Nunca duas revisões finais no mesmo PR/MR.

### 4. Achados

Gravidade: **crítico** (quebra comportamento, perde dado, segurança, trava quebrada, critério
não entregue), **alto** (bug provável de borda, teste de aceite faltando, regressão), **médio**
(dívida, teste fraco), **baixo** (acabamento).

Antes de corrigir, **confira no código** se o achado é real. Achado errado → responda com a
prova; o responsável decide. Crítico, alto e médio: uma rodada com a lista inteira para quem
implementou (`worker`; você em área sensível), cada correção com um teste que falha antes e
passa depois e a bateria inteira rodando. Você confere pelo diff `BASE..HEAD`; **não há nova
revisão por agente**. Se a correção exige decisão de regra ou o achado não fecha, leve ao
responsável. Baixo vira recomendação no corpo.

### 5. Corpo no padrão de empresa

Use o template do projeto (`.gitlab/merge_request_templates/Default.md` ou
`.github/pull_request_template.md`). Escrito para quem não acompanhou o trabalho, sem jargão
interno, cada código citado (D34, #71, spec 003) com uma cláusula dizendo o que é. Título em
Conventional Commits. Seções, nesta ordem:

- `## Contexto`: o problema, por que agora, links para spec, ADR e issue.
- `## O que mudou`: cada comportamento ou arquivo numa linha, antes e depois.
- `## Como testar`: passos reproduzíveis por outra pessoa.
- `## Evidências`: o vermelho antes do verde, portões, screenshot antes e depois quando muda tela.
  Cada evidência diz o seu limite (o que ela não prova: serviço simulado, só build, sem navegador),
  e a suíte completa que não rodou é dita como não rodada.
- `## Riscos e rollback`.
- `## Fora do escopo`.
- `## Revisão`: a linha `- PR reviewer (Fable): **<veredito>**` (ou `(Opus)`) com **um** valor (aprovado,
  aprovado com ajustes, bloqueado, dispensado), os achados numa tabela (gravidade, eixo,
  `arquivo:linha`, problema, o que foi feito) e as recomendações (baixos).
- `## Checklist`: spec conferida item a item, testes novos, portões verdes, design system, docs.

Termina com "Desenvolvido com apoio do Claude Code." Grave o corpo num arquivo.

### 6. Subir e abrir

```sh
git push -u origin <tipo>/<assunto>
gh pr create --base <base> --title "<conventional commit>" --body-file <arquivo>                      # GitHub
glab mr create --target-branch <base> --title "<conventional commit>" --description "$(cat <arquivo>)"  # GitLab
```

**Selos**, logo depois de abrir (`gh pr edit N --add-label` / `glab mr update N --label`):
`revisado-por-fable` (revisão final da `pr-reviewer` com o Fable) ou `revisado-por-opus`
(revisão do `code-reviewer` no Opus, final ou do meio) quando o veredito é aprovado, ou aprovado com ajustes com
todos os crítico, alto e médio fechados. Selo informa, não libera merge. O hook `pr-revisao.sh` nega a abertura sem as seções
ou sem o veredito, e o push direto em branch protegida. Negou? Corrija; nunca contorne.

### 7. Entregar

Mande o link ao responsável com o resumo da revisão e os achados abertos. Por último, comente no
próprio PR/MR (`gh pr comment N --body-file F` / `glab mr note N -m "$(cat F)"`) a lista
**Mudanças na forja** (branch, PR/MR, rótulo, proteção ou variável alterados, uma linha cada) e
repita no relatório. PR importante (código, teste, regra, spec, ADR, deploy, banco, API, ou para
a `main`) espera o rótulo `revisado-por-humano`, que só o responsável põe, depois do último commit.

**"Posso mergear?"**: confira o rótulo humano posterior ao último commit, os portões verdes e
nenhum crítico, alto ou médio aberto. Sem o rótulo, a resposta é "falta a sua revisão", com o link.

## Anti-padrões

- ❌ Rodar a revisão final duas vezes no mesmo PR/MR, ou o Fable num PR/MR comum.
- ❌ Passar ao revisor o seu resumo do que foi feito, ou abrir o PR/MR com relatório de outro head.
- ❌ Chamar revisor por agente para PR/MR sem código.
- ❌ Tratar o veredito como aprovação de merge, ou abrir PR com crítico ou alto aberto (só como
  rascunho, bloqueado).
- ❌ PR com base na `main`; pôr o rótulo `revisado-por-humano`; aprovar o próprio MR
  (`glab mr approve`); merge com `--admin` ou automático.

## Quando travar

- Hook negou o push por não conferir a forja: `gh auth status` / `glab auth status`. Não troque
  de remoto por conta própria.
- Relatório da `pr-reviewer` parcial (portões que não rodaram, forja sem acesso): diga no corpo
  o que não foi verificado.
