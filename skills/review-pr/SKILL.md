---
name: review-pr
description: Use SEMPRE antes de abrir o PR/MR — e quando o responsável pergunta "revisa o PR", "review antes do PR", "posso mergear?", ou a entrega ficou pronta para PR. Pede a revisão final uma vez pela skill pr-reviewer, de preferência numa sessão nova (o code-reviewer no Fable em PR/MR de alto risco, no Opus no comum com código; sem revisor em PR/MR só de doc, spec ou processo), trata os achados por gravidade, chama o revisor-seguranca uma vez, monta o corpo no padrão de empresa e abre o PR/MR para a branch de integração pelo agente forja. Não faz merge de PR importante.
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
  por agente, nem o `revisor-seguranca`. Veredito **dispensado**; quem aprova é o responsável. Pule para o passo 6.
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

### 5. Segurança, uma vez, depois das correções

Com as correções do passo 4 feitas e conferidas, chame o agente `revisor-seguranca` (Opus, só
leitura) uma vez, sobre o código já corrigido. Ele não vê a conversa: o brief leva a branch, a
base, o foco sugerido na linha `revisor-seguranca:` do relatório da `pr-reviewer` e as regras do
projeto. Achado crítico, alto ou médio volta ao `worker`, com um teste por achado, e você confere
pelo diff; não há nova rodada do revisor. Baixo vira recomendação no corpo. O veredito entra na
seção `## Revisão`, numa linha própria:
`- Segurança: **sem achados | aprovado com ajustes | dispensado (PR sem código)**`. Em PR/MR com
código, o hook `pr-revisao.py` só aceita **sem achados** ou **aprovado com ajustes** (todos os
crítico, alto e médio corrigidos); **bloqueado** só em rascunho (`--draft`).

### 6. Corpo no padrão de empresa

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
  `arquivo:linha`, problema, o que foi feito) e as recomendações (baixos). Logo abaixo, a linha
  `- Segurança: **<sem achados | aprovado com ajustes | dispensado (PR sem código)>**`.
- `## Checklist`: spec conferida item a item, testes novos, portões verdes, design system, docs.

Termina com "Desenvolvido com apoio do Claude Code." Grave o corpo num arquivo.

### 7. Subir e abrir (agente `forja`)

Esta sessão não roda comando de forja. Com o corpo gravado em arquivo, chame o agente `forja` com o
caminho do arquivo, a base, o título em Conventional Commits, a branch, o rótulo do selo e, se o
responsável autorizou, a linha "Push autorizado pelo responsável". O `forja` sobe a branch, abre o
PR/MR, põe o selo e devolve os links e a lista **Mudanças na forja**. Comandos que ele roda:

```sh
git push -u origin <tipo>/<assunto>
gh pr create --base <base> --title "<conventional commit>" --body-file <arquivo>                      # GitHub
```

No GitLab:

```sh
glab mr create --target-branch <base> --title "<conventional commit>" --description-file <arquivo>  # GitLab
```

O corpo vai sempre em arquivo, nunca por stdin (`-`) nem por substituição de comando: o hook `pr-revisao` nega stdin e o hook `forja-sozinha` nega a substituição de comando.

**Selos**, logo depois de abrir (`gh pr edit N --add-label` / `glab mr update N --label`):
`revisado-por-fable` (revisão final da `pr-reviewer` com o Fable) ou `revisado-por-opus`
(revisão do `code-reviewer` no Opus, final ou do meio) quando o veredito é aprovado, ou aprovado com ajustes com
todos os crítico, alto e médio fechados. Selo informa, não libera merge. O hook `pr-revisao.sh` nega a abertura sem as seções
ou sem o veredito, e o push direto em branch protegida. Negou? Corrija; nunca contorne.

### 8. Entregar

Mande o link ao responsável com o resumo da revisão e os achados abertos. Por último, o `forja`
comenta no próprio PR/MR (`gh pr comment N --body-file F` / `glab api --method POST projects/:fullpath/merge_requests/N/notes -F body=@F`) a lista
**Mudanças na forja** (branch, PR/MR, rótulo, proteção ou variável alterados, uma linha cada, que
ele devolve na resposta); repita-a no relatório. O `glab mr note create` não tem flag de arquivo, e `< arquivo` deixa o comando dentro do sandbox, onde ele falha com 401. A rota do `glab api` foi conferida só contra o `--help` (14/12). PR importante (código, teste, regra, spec, ADR, deploy, banco, API, ou para
a `main`) espera o rótulo `revisado-por-humano`, que só o responsável põe, depois do último commit.

**"Posso mergear?"**: confira o rótulo humano posterior ao último commit, os portões verdes e
nenhum crítico, alto ou médio aberto. Sem o rótulo, a resposta é "falta a sua revisão", com o link.

## Anti-padrões

- ❌ Rodar a revisão final duas vezes no mesmo PR/MR, ou o Fable num PR/MR comum.
- ❌ Passar ao revisor o seu resumo do que foi feito, ou abrir o PR/MR com relatório de outro head.
- ❌ Chamar revisor por agente (inclusive o `revisor-seguranca`) para PR/MR sem código, ou rodar o
  `revisor-seguranca` antes da revisão final e das correções dela.
- ❌ Tratar o veredito como aprovação de merge, ou abrir PR com crítico ou alto aberto (só como
  rascunho, bloqueado).
- ❌ PR com base na `main`; pôr o rótulo `revisado-por-humano`; aprovar o próprio MR
  (`glab mr approve`); merge com `--admin` ou automático.

## Quando travar

- Hook negou o push por não conferir a forja: `gh auth status` / `glab auth status`. Não troque
  de remoto por conta própria.
- Relatório da `pr-reviewer` parcial (portões que não rodaram, forja sem acesso): diga no corpo
  o que não foi verificado.
