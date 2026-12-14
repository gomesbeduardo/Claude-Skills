---
name: project-init
description: Inicializa um projeto novo com práticas validadas — um grill de descoberta que fixa o produto e a linguagem, depois recomenda os toggles (auth, infra, testing, ci, tooling) e gera a doc do projeto (AGENTS.md-índice + docs/agents/*.md + CLAUDE.md + SETUP-CHECKLIST.md + ADR de INIT). Use quando o usuário quer começar, scaffoldar ou inicializar um projeto novo.
---

# project-init — Orquestrador de Setup de Projeto

Esta skill é o orquestrador do gerador interativo — ela conduz um **grill de descoberta** sobre o produto, **recomenda** os toggles a partir do que o grill revelou, resolve placeholders globais e monta a doc final (índice `AGENTS.md` + arquivos por tópico em `docs/agents/` + `CLAUDE.md` + `SETUP-CHECKLIST.md` + ADR de INIT) a partir dos módulos em `sections/**`.

**Filosofia do fluxo (leia primeiro):** entender antes de decidir. O erro clássico é jogar um checklist de toggles ("precisa de fila? storage? AI?") *antes* de alguém articular o que o produto é — aí as respostas viram chute e o agente só pergunta, nunca recomenda. Aqui a ordem é invertida: **primeiro o grill fixa produto, linguagem e restrições; só então os toggles são derivados disso** (o agente recomenda, o usuário confirma). Restrições que num fluxo toggle-first apareceriam como correção tardia (ex.: "o async vive num orquestrador externo, então não preciso de fila in-app") entram como **input**, não como retrabalho.

**Paths**: `manifest.json`, `validate.mjs`, `generate.mjs`, `sections/**` e `EXAMPLE-OUTPUT.md` moram no diretório desta skill (o mesmo deste SKILL.md) — ao rodar comandos, use o path absoluto desse diretório. Os artefatos de output são escritos no **projeto-alvo** (o cwd da sessão), nunca no diretório da skill.

## Orquestrador — como o agente usa esta skill

Este documento não é lido pelo usuário final: é a fonte de instruções pro agente que conduz o setup. O fluxo tem **sete atos**:

- **Ato 0 — fit-check** (portão): só segue se for o perfil coberto.
- **Ato 1 — grill de descoberta**: entrevista implacável, uma pergunta por vez, que fixa produto, linguagem/domínio e restrições. Produz o `--purpose`, a matéria do glossário e do ADR, e os *sinais* pros toggles.
- **Ato 2 — recomendação e confirmação de toggles**: o agente deriva o conjunto de toggles do grill (via `signals` do manifesto), apresenta com justificativa e o usuário confirma/vira. Fecha com o `assemble`.
- **Ato 3 — geração determinística** (`generate.mjs`).
- **Ato 4 — aprofundamento**: travas dispensadas + `decisoes:` por módulo + recomendações derivadas do grill + pergunta aberta.
- **Ato 5 — autoria**: ADR de INIT, glossário (`domain-vocabulary.md`), `CLAUDE.md`, `SETUP-CHECKLIST.md`.
- **Ato 6 — check-output** (último passo obrigatório).

Regras invariantes:

1. Ler este arquivo do início ao fim antes de começar.
2. **A montagem é determinística — nunca transcrever corpo de módulo na mão.** O agente autora só o que exige juízo: o glossário, o ADR, o `CLAUDE.md` e o `SETUP-CHECKLIST.md`.
3. Consultar `manifest.json` pra saber quais módulos existem, suas dependências (`deps`/`toggleDeps`), os `signals` de cada toggle e a ordem canônica (`canonicalOrder`).
4. Rodar `node validate.mjs assemble '<togglesJSON>'` e `node generate.mjs` **de verdade** — nunca reproduzir o fecho de dependência de cabeça.
5. Aplicar divergências **editando os docs do projeto-alvo** — nunca os módulos-fonte da skill no meio do setup.
6. Rodar `node validate.mjs check-output <dir> '<togglesJSON>' <app-name>` no fim — o output só está pronto com `CHECK-OUTPUT OK`.
7. **Nunca escrever scaffold de aplicação** no projeto-alvo — nada em `src/`, `prisma/`, config de build. Isso é código do produto e envelhece; a doc descreve, o time escreve.
8. **O `.claude/**` é exceção deliberada à regra 7** — não é código do produto, é o contrato de trabalho com agentes, e vem pronto do `payload/` (ver **Output** § 7). O motivo: a doc gerada *nomeia* esses artefatos (review agents, `/review-pr`, skills locais). Descrever sem entregar produzia doc órfã — texto afirmando que existiam, e ninguém os criava. O `check-output` agora falha se um artefato prometido não estiver lá.

## Convenção de placeholders

Dois tipos de placeholder aparecem nos módulos em `sections/**`. Nos dois casos o placeholder é escrito literal com `<` e `>` — nunca `&lt;`/`&gt;`.

- **Globais** — `<app-name>`, `<deploy-provider>`. Resolvidos durante o setup e substituídos por valores reais. São os únicos dois globais; o `check-output` barra qualquer um remanescente.
- **De domínio / ilustrativos** — `<entity>`, `<Entity>`, `<ROLE_A>`, `<ROLE_B>`, `<role>`, `<auth-helper>`, `<critical-domain>`, etc. São marcadores "põe teu termo aqui" nos **exemplos de código** (doc viva). Ficam **literais** por default e são trocados pelo código real na primeira feature.

**Mudança importante de filosofia — não repetir o erro dos "campos fixos":** o domínio NÃO é um template de entidade+papéis+dinheiro. O glossário real (`docs/agents/domain-vocabulary.md`) é **autorado pelo agente a partir do grill** e pode ter 0, 1 ou N entidades, papéis, estados e conceitos — inclusive nenhum conceito de dinheiro. As flags `--entity`/`--roles` do `generate.mjs` são só **substituição cosmética opcional** dos exemplos de código (quando o grill revelou um termo central claro); elas não definem o domínio, e não existe flag privilegiada de "money". O agente **nunca inventa** termo de domínio — o que o grill não fixou fica linha-semente explícita no glossário. Ao substituir, respeitar a capitalização de cada variante: `<entity>` minúsculo, `<Entity>` PascalCase, `<ROLE_A>` no formato de enum do projeto (ex.: caixa alta).

## Ato 0 — fit-check

Antes de qualquer coisa, sempre:

- "O projeto é um web app Next.js + Prisma + Postgres?" — é o **único perfil que esta skill cobre**. Se não for, **parar aqui**: dizer explicitamente o que a skill não cobre e não gerar nada. Doc errada com confiança é pior que nenhuma doc.
- Captar o nome do app (`<app-name>`) — pode vir aqui ou cair naturalmente no grill.

**Escapatória (fast-path):** se o usuário deixar claro que é um projeto simples/conhecido e quer ir direto, o grill fica **raso** (ver Ato 1 — profundidade escala com a névoa), mas o Ato 2 (recomendação de toggles) **sempre acontece** — é onde o agente agrega valor.

## Ato 1 — grill de descoberta

Inspirado no `/grilling` + `/domain-modeling`, mas focado no init de projeto. **Não delega** pra skill externa — o protocolo vive aqui.

**Princípios:**

- **Uma pergunta por vez**, esperando a resposta antes da próxima. Pergunta composta confunde.
- **Recomendar uma resposta em cada pergunta** (com o porquê) — o usuário reage a algo concreto, não ao vazio.
- **Fato se busca, decisão se pergunta.** O que dá pra descobrir no contexto/código, o agente descobre; o que é escolha do usuário, põe a ele e espera a resposta.
- **Andar pela árvore resolvendo dependências** — a resposta de uma pergunta abre ou fecha as próximas.
- **Profundidade escala com a névoa**: grillar fundo onde há ambiguidade, raso onde o usuário já é claro. Não grillar um to-do app como se fosse um ERP.
- **Não gerar nada até haver entendimento compartilhado.**

**A pauta que o grill precisa fixar** (não é um questionário rígido):

- **Produto** — o que é, pra quem, que problema resolve. → vira o `--purpose` e o Contexto do ADR.
- **Linguagem / domínio** — as entidades, atores, estados e conceitos REAIS. Distinguir **entidade armazenada** (vira tabela) de **deliverable/conceito** (o que o produto produz — pode ser um agregado, não vira tabela). → vira o glossário. *(Confundir entidade com deliverable é o erro clássico; forçar essa distinção aqui.)*
- **Fluxos reais** — as jornadas centrais do usuário.
- **Sistemas externos** — com o que o app conversa (orquestrador de workflow, storage, email, IA, provedor de pagamento, etc.). **Crítico**: é aqui que aparecem tanto os sinais de toggle quanto as restrições de fronteira (ex.: "um sistema externo escreve no banco?" → decidir agora que não, que passa por API com token de serviço).
- **Auth / acesso** — quem loga, quantos tiers de acesso, de que domínio.
- **Escala / ambição** — tráfego, tamanho do time, cadência de deploy. → alimenta observability/ci/testing.
- **Forja do repositório** — o código vai para **GitHub** ou **GitLab**? Recomendar GitHub (padrão) salvo sinal de que a empresa usa GitLab. → vira `--forge github|gitlab`: com `gitlab` o gerador troca PR por MR, `gh` por `glab` e põe o template em `.gitlab/merge_request_templates/Default.md`. O CI (`.github/workflows/**`, `gh run`) dos módulos `ci-*` continua escrito para GitHub Actions: com GitLab, o Ato 4 adapta o CI para `.gitlab-ci.yml`.
- **Fora de escopo** — o que o produto explicitamente NÃO é agora.

**Como isso conecta com os toggles:** o agente conduz o grill *ouvindo os `signals` do manifesto* (ver **Manifesto**) — cada toggle tem um `signal:` que descreve o que no produto o justifica. O agente **não faz 15 perguntas frias de toggle**; ele escuta o grill e só investiga onde o sinal ficou ambíguo. Ao fim do Ato 1 ele tem material pra **recomendar** cada toggle, não pra perguntar cada um.

## Ato 2 — recomendação e confirmação de toggles

Com o grill fechado, o agente **deriva** um conjunto de toggles proposto e o apresenta pro usuário confirmar — a entrevista vira revisão-de-recomendações, não quiz.

1. Pra cada toggle em `manifest.toggles` (exceto `core`, sempre on), decidir ON/OFF conforme o grill revelou (ou não) o `signal:` correspondente.
2. Apresentar como tabela: **toggle · recomendação (ON/OFF) · por quê** — o sinal do grill que justifica, ou a ausência dele. Ser explícito quando a recomendação é OFF por algo que o grill mostrou (ex.: "redis-bullmq: OFF — o async vive num orquestrador externo, não no repo").
3. O usuário confirma o conjunto ou vira toggles específicos. Toggle é aditivo e isolado — não precisa resolver pré-requisitos na mão; o `assemble` fecha `toggleDeps` depois.
4. Se `ci-cd` acabar ON, perguntar `<deploy-provider>` (só nesse caso — não há placeholder de deploy fora dele).
5. Rodar `node validate.mjs assemble '<togglesJSON>'` (ver **Algoritmo de montagem**). Se o `assemble` avisar que `ci-cd` entrou por fecho (`deps: ... forçou ci-cd`) e o provedor não foi perguntado, perguntar `<deploy-provider>` **agora** — deploy ativo sem provedor deixa placeholder global órfão (o `check-output` barra).

## Manifesto

`manifest.json` é a fonte de verdade sobre módulos disponíveis:

```json
{ "canonicalOrder": [], "docs": {}, "toggles": {}, "deps": {}, "toggleDeps": {}, "signals": {} }
```

- `canonicalOrder` — lista de ids de módulo, na ordem final de montagem do doc (45 módulos hoje).
- `docs` — registro dos arquivos-alvo em `docs/agents/`: mapeia o nome do arquivo (sem `.md`) para o título usado como `#` heading do arquivo gerado. A ordem das chaves é a ordem canônica do índice `AGENTS.md` e das linhas `file:` do assemble. Todo módulo declara em qual arquivo mora via campo `doc:` no frontmatter, apontando pra uma chave deste registro — o validador rejeita `doc:` que não exista aqui e chave daqui sem módulo algum.
- `toggles` — mapeia cada toggle (`core`, `auth`, `rbac`, `redis-bullmq`, `storage`, `email`, `whatsapp`, `ai`, `observability`, `integration`, `e2e`, `ci-cd`, `quality`, `mutation`, `agent-tooling`, `skill-overrides`) para a lista de ids de módulo que ele ativa. `core` é sempre ativo, nunca recomendado nem perguntado — dois módulos vivem em `core` desde sempre-on: `env-validation` (schema Zod de `process.env`, validado no boot) e `caching` (modelo `'use cache'`/`cacheLife`/`cacheTag` do Next.js 16). `observability` é toggle próprio (error tracking + logs estruturados); `security-scan` NÃO é toggle — é módulo dentro do bloco `ci-cd` (scan de dependências + secrets em CI).
- `deps` — mapeia cada id de **módulo** para a lista de ids que ele requer (dependências transitivas de conteúdo). É referencial, a nível de módulo, e existe pro cross-check do validador — não dirige a montagem por si só.
- `toggleDeps` — mapeia cada **toggle** para a lista de toggles que ele requer. É o que dirige o fecho de dependência da montagem, resolvido no nível certo (toggle, não módulo): `rbac` sozinho não basta como conjunto coerente, então `toggleDeps.rbac = ["auth"]` garante que ativar `rbac` puxa o toggle `auth` inteiro. Hoje: `rbac → auth`, `quality → ci-cd`, `mutation → ci-cd`, `skill-overrides → agent-tooling`.
- `payload` — registro dos arquivos `.claude/**` que o projeto-alvo recebe **prontos**: mapeia o path relativo (dentro de `payload/`, que espelha `.claude/` exatamente) pra `{ "toggles": [...] }`. O arquivo é emitido só quando **todos** os toggles da lista estão ativos (semântica E) — `rbac-reviewer` pede `["agent-tooling","rbac"]`, então projeto sem RBAC não recebe um revisor de RBAC que não teria o que checar.
- `reviewers` — subconjunto de `payload`: mapeia o path de cada review agent pra sua linha de descrição. O `generate.mjs` usa isso pra preencher `{{REVIEWERS_LIST}}` e `{{REVIEWERS_ASSESSMENT}}` no `/review-pr` **a partir dos que de fato foram emitidos** — o comando nunca cita um agent que não existe no projeto.
- `signals` — mapeia cada toggle (exceto `core`) pra uma frase: **o que no produto justifica o toggle**. É o que o agente usa no Ato 2 pra *recomendar em vez de perguntar cold*, e o que ancora a recomendação numa evidência do grill (não em vibe). `validate.mjs` exige um `signal` pra todo toggle não-`core` e rejeita `signal` que não aponte pra um toggle existente.

`validate.mjs` cruza este manifesto contra os módulos reais em `sections/**` e falha se houver inconsistência (módulo sem entrada no manifesto, id órfão em `canonicalOrder`, dependência apontando pra id inexistente, toggle sem `signal`, termo não-agnóstico no corpo de um módulo). O subcomando `node validate.mjs assemble '<togglesJSON>'` faz o dry-run real da montagem: aplica o fecho transitivo de `toggleDeps` sobre os toggles recebidos, coleta os módulos (`core` + toggles habilitados, originais ou forçados pelo fecho), ordena por `order` e imprime a lista final, seguida do agrupamento por arquivo de destino (linhas `file: <doc>.md <- <ids na ordem interna>` — arquivo sem módulo ativo não aparece) — avisando quais toggles foram forçados por dependência (linha `deps: <origem> forçou <toggle>`). O agente deve **rodar esse comando de verdade** ao final do Ato 2, não tentar reproduzir o fecho manualmente de cabeça — é fácil esquecer um `toggleDeps` transitivo.

**Nota sobre frontmatter de módulo**: o frontmatter de cada módulo em `sections/**` é intencionalmente restrito a **escalares e flow-lists simples** — `chave: valor` (string/número, sem aspas obrigatórias) e `requires: [a, b, c]` (lista flow numa linha só). `validate.mjs` faz o parse com regex linha-a-linha (`/^(\w+):\s*(.*)$/`), não é um parser YAML completo: não suporta blocos aninhados, listas multi-linha, strings multi-linha (`|`, `>`) nem mapas aninhados. Quem criar um módulo novo deve manter o frontmatter nesse formato simples — estrutura YAML mais rica quebra o parse silenciosamente. O campo opcional `travas:` é um escalar de linha única com as travas candidatas do módulo pro `CLAUDE.md`, separadas por ` | ` (pipe, não vírgula — trava é frase e frase tem vírgula). O campo opcional `decisoes:` segue o mesmo formato e carrega as perguntas do aprofundamento — os pontos em que o default do módulo costuma variar por projeto. O campo opcional `artefatos:` é o **contrato anti-órfão**: lista separada por vírgula dos artefatos `.claude/**` que o corpo do módulo promete (`quality-reviewer, review-pr, …`, pelo nome que a doc usa — pasta pra skill, basename pra agent/command). O validador cruza nos dois sentidos e falha em ambos: artefato declarado sem arquivo em `payload/` (doc órfã) e arquivo em `payload/` que nenhum módulo declara (payload que a doc não menciona). *(Nota: `signals`, `payload` e `reviewers` moram no `manifest.json`, não no frontmatter do módulo.)*

## Algoritmo de montagem

1. Ler `manifest.json` e todos os módulos em `sections/**`.
2. **Ato 1 (grill)** — conduzir o grill de descoberta, coletando: (a) produto/`--purpose`; (b) o glossário real (entidades, papéis, estados, conceitos, deliverables); (c) restrições de fronteira; (d) os sinais que justificam cada toggle. `<app-name>` sempre; `<deploy-provider>` só se `ci-cd` entrar (Ato 2).
3. **Ato 2** — derivar e confirmar os toggles; montar o JSON de toggles ativos (só as chaves ON — ex.: `{"auth":true,"storage":true,"ci-cd":true}`) e rodar `node validate.mjs assemble '<togglesJSON>'`. O comando aplica o fecho transitivo de `toggleDeps` e devolve a lista ordenada final de ids — **essa lista, não as respostas brutas, dirige a montagem a partir daqui**.
4. **Ato 3** — geração determinística (**nunca transcrever corpo de módulo na mão**):

   ```bash
   node generate.mjs --toggles '<togglesJSON>' --out <dir-do-projeto> --app-name <nome> \
     [--deploy-provider <X>] [--entity <termo> se o grill fixou uma entidade central] \
     [--roles '<A>,<B>' idem] [--forge github|gitlab (padrão github)] --purpose '<1-2 frases do produto, do grill>'
   ```

   Escreve os `docs/agents/*.md`, o `AGENTS.md`, o `.claude/**` (payload — ver **Output** § 7), o `docs/adr/0001-init.md` (stub), o `docs/specs/README.md`, o `docs/adr/README.md` e o template de PR (`.github/pull_request_template.md`, ou `.gitlab/merge_request_templates/Default.md` com `--forge gitlab`) — todos de `templates/`, sem sobrescrever o que já existe — e o `LESSONS.md` (stub, quando `agent-tooling` ativo), já com as substituições globais aplicadas. `--purpose` é sempre passado; `--entity`/`--roles` são cosméticos e só entram quando o grill fixou um termo central claro — senão os exemplos ficam com placeholder literal. Imprime no stdout as travas candidatas e as `decisoes:` com ponteiro de origem. Com `--forge gitlab` e `ci-cd` ativo, imprime também um **AVISO**: o CI/deploy do `ops.md` continua sendo GitHub Actions (os módulos de CI não são reescritos) e precisa ser portado para `.gitlab-ci.yml`; o `ops.md` gerado leva uma nota no topo dizendo o mesmo. Os templates (`docs/specs/README.md`, `docs/adr/README.md`, template de PR/MR) já existentes são mantidos (o stdout diz `mantido (já existe)`); com `--force` são sobrescritos.
5. **Ato 4** — conduzir o aprofundamento e revisar o scaffold (seção própria abaixo) — travas e decisões saem no stdout do passo 4.
6. **Ato 5** — o ADR de INIT é escrito pela sessão principal a partir das respostas do grill (Atos 1–4) — pelo subagente `spec-writer` (Fable) só se ele fixar regra de negócio, cálculo ou modelo de dados —, com revisão básica do `reviewer-sonnet` (modo spec) **antes** de o responsável aceitar; autorar também as linhas do glossário, o `CLAUDE.md`, o `SETUP-CHECKLIST.md` (ver **Output**) **e fechar as lacunas `{{TODO:}}` do payload** — as partes de juízo, já refletindo as decisões do Ato 4. As travas vêm do stdout do passo 4, menos as dispensadas; as lacunas também saem no stdout, com o arquivo de destino.
7. **Ato 6** — rodar `node validate.mjs check-output <dir-do-projeto> '<togglesJSON>' <app-name>` (o **mesmo** JSON de toggles do Ato 2 — sem ele não há como saber qual payload deveria existir) — falha ruidosa se houver link quebrado, placeholder global remanescente, artefato faltando (docs, índice, `CLAUDE.md`, `SETUP-CHECKLIST.md`, ADR, `docs/specs/README.md`, `docs/adr/README.md`, template de PR/MR no caminho da forja, `.claude/**`) ou lacuna `{{TODO:}}` do payload não fechada. Só declarar o setup pronto com `CHECK-OUTPUT OK`.

## Ato 4 — aprofundamento e revisão do scaffold

O scaffold é o **default validado** — o aprofundamento pergunta onde *este* projeto diverge dele. Roda sempre **depois** da geração, sobre coisa concreta: é mais fácil reagir a um doc existente do que imaginar divergências no abstrato. Como o grill (Ato 1) já drenou boa parte das divergências, este ato costuma ser mais curto que num fluxo toggle-first.

- **Travas dispensadas**: o `generate.mjs` imprime as travas candidatas (união dos `travas:` dos módulos ativos, com ponteiro pro arquivo/seção de origem). Apresentar e perguntar: "Alguma destas NÃO deve ser trava absoluta neste projeto?". Default: todas entram no `CLAUDE.md`. Trava dispensada não é apagada da doc — só não é promovida a trava; o corpo do módulo dela continua no `docs/agents/` correspondente.
- **Decisões por módulo**: o campo `decisoes:` dos módulos ativos (impresso pelo generate com o ponteiro do doc onde o default mora). Perguntar **uma por vez**, na ordem impressa. "Manter default" é resposta válida e não gera edição.
- **Recomendações derivadas do grill**: cruzar o que o grill revelou com o scaffold e **propor** divergências que o usuário talvez não veja — ex.: produto B2B corporativo → OTP em vez de magic link (scanner corporativo consome o link antes do usuário); sistema externo que precisa escrever dado → API com token de serviço em vez de acesso direto ao banco; mais papéis do que os tiers previstos → modelar a hierarquia RBAC agora. Cada recomendação é proposta com o porquê e aguarda aceite — nunca edição automática.
- **Pergunta aberta**: "Algo mais em que este projeto diverge do padrão gerado?"
- **Revisão**: cada divergência vira edição no doc gerado correspondente (o ponteiro diz onde) — editar a **cópia do projeto-alvo**, nunca `sections/**` da skill no meio do aprofundamento.
- **Divergência que muda toggle** (ex.: descobre-se que precisa de storage): re-rodar o `generate.mjs` com os toggles corrigidos **antes** de qualquer edição de conteúdo — regenerar sobrescreve os docs (por isso a guarda `--force`). Ordem sempre: toggles fecham primeiro, edições por último. O ADR e o `LESSONS.md` já preenchidos **não** são sobrescritos (o generate só escreve o stub se o arquivo não existir).
- **Colheita**: divergência que valeria pra *todo* projeto futuro (o default do módulo está errado ou envelheceu) é candidata a atualizar o módulo-fonte — anotar e **sugerir ao final da sessão**, nunca editar `sections/**` no meio do setup.

## Output

O gerador produz os artefatos abaixo no projeto-alvo: doc, checklist e o contrato `.claude/**` — nunca scaffold de aplicação (`src/`, `prisma/`, config de build). A doc canônica é fatiada por tópico em `docs/agents/` — cada arquivo carrega só quando a tarefa precisa dele — e `AGENTS.md` é o índice curto que aponta pra elas.

Os artefatos 1, 2, 5, 7 e o **stub** do 6 são escritos pelo `generate.mjs`; o `CLAUDE.md` (3), o `SETUP-CHECKLIST.md` (4), as **linhas do glossário** (parte do 1), o **corpo do ADR** (6) e as **lacunas `{{TODO:}}` do payload** (parte do 7) são autorados pelo agente no Ato 5.

**Divisão de trabalho — o agente orquestra, não transcreve.** Nada de corpo de módulo, nem de review agent, nem de skill local é escrito à mão: tudo sai de `sections/**` e `payload/**` pelo `generate.mjs`. O juízo do agente entra em quatro lugares só: conduzir o grill, curar as travas, autorar glossário/ADR/`CLAUDE.md`/`SETUP-CHECKLIST.md`, e fechar as lacunas nomeadas do payload.

### 1. `docs/agents/<doc>.md` — um arquivo por linha `file:` do assemble

Para cada linha `file: <doc>.md <- <ids>` da saída do `assemble`, o `generate.mjs` escreve `docs/agents/<doc>.md` contendo, nesta ordem:

1. `# <título>` — título vindo de `manifest.docs[<doc>]`.
2. Somente se o corpo resultante contiver placeholder de domínio, uma nota de uma linha logo abaixo do título: `> Placeholders de domínio são literais de propósito — ver convenção em AGENTS.md.`
3. Somente se o corpo resultante contiver bloco de código, a nota de doc viva: `> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.`
4. Os corpos dos módulos listados na linha, naquela ordem, com as substituições cosméticas (`<entity>`/`<Entity>`/`<ROLE_A>`/`<ROLE_B>`, quando dadas) aplicadas. Cada módulo já traz seu próprio `##` no corpo — não duplicar heading.

**`docs/agents/domain-vocabulary.md` é caso especial (glossário emergente):** o generate emite só o cabeçalho + o template-guia. O agente **autora as linhas reais do glossário no Ato 5**, a partir do grill — um termo por linha (entidade, papel, estado, conceito, deliverable — quantos forem), sempre distinguindo **entidade armazenada** de **deliverable/conceito agregado**. Termo que o grill não fixou fica linha-semente explícita (ex.: "entidade central — modelagem pendente, nome real na 1ª feature"). Não há mais "remover a linha de dinheiro": dinheiro só aparece se for um termo real do domínio.

Arquivo sem linha `file:` correspondente **não é criado** — toggle desativado não deixa arquivo vazio nem entrada de índice pra trás.

### 2. `AGENTS.md` — índice

Índice curto apontando pros arquivos de `docs/agents/` — nunca repete conteúdo deles. Um bullet por arquivo emitido, na ordem das linhas `file:`; os nomes de seção vêm do campo `title` do frontmatter de cada módulo:

```markdown
# AGENTS.md — <app-name>

Índice da doc canônica, que mora em arquivos próprios sob `docs/agents/` — cada um
carrega só quando a tarefa precisa dele.

> **Filosofia desta doc**: conceitos e decisões com ponteiros pro código real. Os blocos de
> exemplo são sementes do nascimento do projeto — convergem pra ponteiros conforme o código
> real aparece (ver "Pós-primeira-feature" no SETUP-CHECKLIST.md).

> Gerado pela skill project-init. Placeholders de domínio (`<ROLE_A>`, `<ROLE_B>`, `<entity>`, etc.) ficam
> literais de propósito — substitua pelos termos reais do domínio deste projeto antes de usar em produção.

## Índice

- [<Título do arquivo>](docs/agents/<doc>.md) — <titles dos módulos do arquivo, separados por ` · `>
```

### 3. `CLAUDE.md`

Quickref curto, não a doc completa. Abre com o propósito do produto (as 1-2 frases que o grill fixou no Ato 1, passadas via `--purpose`) — travas sem contexto não orientam ninguém. Depois, quatro partes:

- **Travas absolutas** — a união dos campos `travas:` do frontmatter dos módulos da lista final, menos as dispensadas no Ato 4. Uma linha por trava, deduplicando equivalentes (ex.: "Unauthorized" genérico aparece em `security-baseline` e `helpers-auth`), cada uma com ponteiro pro arquivo onde o porquê mora (`docs/agents/<doc>.md § <seção>`).
- **Ponteiros** — uma linha por *grupo* com toggle ativo, apontando pra arquivo + seção em `docs/agents/` (ex.: "RBAC → ver `docs/agents/architecture.md` § RBAC" quando `rbac` estiver ativo). O arquivo vem do campo `doc:` do módulo; a seção é o `##` do corpo dele. Grupos/toggles desativados não aparecem.
- **Navegação** — tabela "Tarefa → Leia ANTES de mexer", com uma linha por arquivo emitido que tenha consulta por tarefa (linhas de arquivos não emitidos são omitidas):

  | Tarefa | Leia |
  |---|---|
  | Nomear entidade/papel/conceito novo | `docs/agents/domain-vocabulary.md` |
  | Feature nova / server action / schema | `docs/agents/architecture.md` |
  | Escrever/revisar código | `docs/agents/code-conventions.md` |
  | UI / componente | `docs/agents/ui-conventions.md` |
  | Implementar / testar | `docs/agents/testing.md` |
  | Integração externa | `docs/agents/integrations.md` |
  | Branch / commit / PR | `docs/agents/git-workflow.md` |
  | CI / deploy / qualidade | `docs/agents/ops.md` |
  | Fluxo de trabalho com agentes | `docs/agents/agent-workflow.md` |
  | Spec / regra de negócio / tela nova, antes de codar | `docs/agents/spec-first.md` (+ `docs/specs/README.md`) |
  | Decisão difícil de desfazer | `docs/adr/README.md` |
  | Por que decidimos assim no início | `docs/adr/0001-init.md` |

  `stack`, `structure` e `setup` ficam fora da tabela — são contexto de leitura única, não consulta recorrente por tarefa.
- **Memória** — só com toggle `agent-tooling` ativo: uma linha fechando o quickref — "`LESSONS.md` cronológico registra erros que custaram tempo; lição recorrente sobe pra trava aqui". O pipeline detalhado mora em `docs/agents/agent-workflow.md`.

### 4. `SETUP-CHECKLIST.md`

Base: a seção "Checklist pré-primeiro-commit" de `core/new-project-setup.md`, sempre incluída (é `core`). Em seguida, um bloco por toggle ativo que tiver passo de instalação ou setup manual associado — comandos exatos, não descrição vaga:

Os comandos abaixo são listados no checklist para o responsável rodar. O agente nunca executa uma instalação desta tabela sem antes perguntar ao responsável por modal (`AskUserQuestion`).

| Toggle ativo | Comando(s) a listar no checklist |
|---|---|
| `redis-bullmq` | `pnpm add bullmq ioredis`; subir serviço `redis` no `docker-compose.yml`; rodar `pnpm dev:workers` em terminal separado |
| `storage` | `pnpm add @aws-sdk/client-s3`; configurar `R2_ENDPOINT`/`R2_ACCESS_KEY_ID`/`R2_SECRET_ACCESS_KEY`/`R2_BUCKET_NAME` |
| `email` | `pnpm add resend`; configurar API key do provedor |
| `whatsapp` | configurar credenciais da API (integração via `fetch` direto, sem SDK) |
| `ai` | `pnpm add ai @ai-sdk/openai` (+ `@ai-sdk/google`/`@ai-sdk/xai` conforme provider) |
| `observability` | `pnpm add @sentry/nextjs pino` (exemplo: trocável por qualquer error tracker/logger equivalente); rodar wizard do Sentry (`pnpm exec @sentry/wizard@latest -i nextjs`) ou configurar manualmente conforme módulo `observability` |
| `integration` | garantir driver de integration test (pglite) instalado; suite roda via `pnpm test:integration` |
| `e2e` | `pnpm create playwright` (ou `pnpm add -D @playwright/test && pnpm exec playwright install`) |
| `ci-cd` | criar secrets do repo listados em `env-secrets` (`PAT_AUTOMERGE`, `REGISTRY_URL`/`REGISTRY_USER`/`REGISTRY_PASSWORD`, `DEPLOY_WEBHOOK`/`DEPLOY_TOKEN` e variantes staging/worker) no provedor de CI; `ci-cd` inclui o módulo `security-scan` — nenhuma instalação local extra, mas adicionar o workflow (ou job) de `pnpm audit --audit-level=high` + `gitleaks` (exemplo, trocável) em `.github/workflows/`; criar `scripts/setup-worktree.sh` com o conteúdo do módulo `worktrees` (`docs/agents/git-workflow.md § Worktrees`), `chmod +x`, e apontar o hook de setup do gerenciador de worktrees pra `./scripts/setup-worktree.sh` — sem isso toda worktree nova sobe sem `.env` e sem artefato gerado |
| `quality` | `pnpm add -D jscpd`; `pnpm quality:measure && pnpm quality:baseline`; commitar `quality-baseline.json` |
| `mutation` | `pnpm add -D @stryker-mutator/core @stryker-mutator/vitest-runner`; criar `stryker.conf.json` a partir do template do módulo |
| `agent-tooling` | pedir ao responsável que rode `npx -y skills add mattpocock/skills --skill setup-matt-pocock-skills --agent claude-code`, seguido da skill `setup-matt-pocock-skills` (configura issue tracker, triage e layout de domain docs — 1x por projeto). **Nenhum passo de criar review agent ou skill local** — o `.claude/**` já veio pronto do payload (ver § 7); o que resta é conferir se as lacunas foram fechadas, e o `check-output` cobra isso. **Rótulos de revisão** (criar 1x no repo, com o comando da forja escolhida): selos dos revisores (fable, opus, sonnet), que a sessão principal põe e **não liberam merge** — GitHub: `gh label create revisado-por-fable --color 1D76DB --description "pr-reviewer (Fable) aprovou o diff"` `gh label create revisado-por-opus --color 5319E7 --description "reviewer-opus fechou as revisões"` e `gh label create revisado-por-sonnet --color FBCA04 --description "reviewer-sonnet fechou as revisões"`; GitLab: `glab label create --name revisado-por-fable --color '#1D76DB' --description 'pr-reviewer (Fable) aprovou o diff'` `glab label create --name revisado-por-opus --color '#5319E7' --description 'reviewer-opus fechou as revisões'` e `glab label create --name revisado-por-sonnet --color '#FBCA04' --description 'reviewer-sonnet fechou as revisões'`. `revisado-por-codex` só quando o revisor adversário for ligado (mesmo comando, `--color 0E8A16`). **Passo do responsável, não do agente:** criar o rótulo `revisado-por-humano` (GitHub: `gh label create revisado-por-humano --color B60205 --description "revisão humana feita depois do último commit"`; GitLab: `glab label create --name revisado-por-humano --color '#B60205' --description 'revisão humana feita depois do último commit'`) — é o único que libera merge de PR importante e o hook global nega a qualquer agente criá-lo ou pô-lo; marcar a linha no checklist como `[responsável]` |
| `skill-overrides` | criar/editar `.claude/settings.json` com a chave `skillOverrides`; liberar esse arquivo no `.gitignore` de `.claude/*` |

Toggles sem linha na tabela (ex.: `auth`, `rbac`) não têm passo de instalação de pacote — o setup deles é só código/convenção, já coberto pela doc em `docs/agents/`.

Ao final do checklist, **sempre** incluir o bloco de pós-primeira-feature — é o gatilho que converte a doc de nascimento em doc viva (sem ele, placeholder e exemplo ficam órfãos pra sempre):

```markdown
## Pós-primeira-feature (voltar aqui quando a primeira feature real mergear)

- [ ] Resolver os placeholders de domínio restantes (linhas-semente de `docs/agents/domain-vocabulary.md`)
- [ ] Substituir blocos de exemplo por ponteiros pro código real (`arquivo:linha`) nos `docs/agents/*.md`
- [ ] Revisar as travas do `CLAUDE.md` contra o que o projeto virou — dispensar ou adicionar conforme a prática
```

### 5. `LESSONS.md` (stub, só com `agent-tooling` ativo)

Escrito pelo `generate.mjs` quando o módulo `agent-workflow` está na lista final (e o arquivo ainda não existe): cabeçalho com o formato de entrada (data, contexto, regra) e o lembrete de promoção lição→trava. O contrato completo mora em `docs/agents/agent-workflow.md`.

### 6. `docs/adr/0001-init.md` — ADR de INIT

O `generate.mjs` escreve um **stub sempre** (se o arquivo não existir). O agente **preenche no Ato 5**, a partir do grill — a escrita é da sessão principal (ou do subagente `spec-writer`, com brief das respostas do grill, só se o ADR fixar regra de negócio, cálculo ou modelo de dados; sem presumir regra), a sessão principal leva as perguntas abertas ao responsável por modal, e o `reviewer-sonnet` (modo spec) faz a revisão básica antes de o responsável aceitar: contexto do produto, decisões de toggle (o que ficou ON/OFF e **por quê** — a razão derivada do grill), domínio/linguagem (com a distinção entidade-vs-deliverable), restrições/invariantes de nascimento, fora de escopo. É o registro narrativo do "o quê e por quê" do init — o companheiro do glossário (que carrega os *termos*) e do `CLAUDE.md` (que carrega as *travas*). Seções que não se aplicam são removidas; não é template de campos fixos. Regenerar o scaffold **não** sobrescreve um ADR já preenchido.

### 7. `.claude/**` — o contrato de trabalho com agentes (payload)

O `generate.mjs` copia de `payload/` (que espelha `.claude/` exatamente) todo arquivo cujos toggles em `manifest.payload` estejam **todos** ativos. Hoje: 4 review agents (lentes em Opus, effort high, só leitura), o comando `/review-pr`, 5 skills project-local e 2 configs (`time-de-agentes.json` e `pr-review.json`, esta com as listas padrão do hook global de PR). Nada disso é transcrito pelo agente.

**Por que existe**: a doc gerada nomeia esses artefatos. Descrever sem entregar produzia doc órfã — o texto afirmava que os review agents existiam, o checklist não mandava criá-los, e nenhum projeto os tinha. O contrato agora é bidirecional e verificado: o módulo declara em `artefatos:` o que promete, e o `check-output` falha se o arquivo não estiver no alvo.

Três tipos de lacuna no corpo do payload:

| Forma | Quem fecha | Sobrevive ao generate? |
|---|---|---|
| `<app-name>`, `{{BASE_BRANCH}}`, `{{MAIN_BRANCH}}`, `{{REVIEWERS_LIST}}`, `{{REVIEWERS_ASSESSMENT}}` | `generate.mjs`, deterministicamente | não — se sobrar, é bug do gerador e o `check-output` acusa |
| `{{#toggle}}…{{/toggle}}` | `generate.mjs` — mantém o bloco se o toggle está ativo, remove se não | não |
| `{{TODO:nome}}` | **o agente, no Ato 5**, a partir do grill | sim, de propósito — e o `check-output` **falha** se ainda estiver lá |

`pr-review.json` não tem lacuna: já nasce com os valores padrão do hook. As `{{TODO:}}` são os pontos que exigem domínio e não dá pra adivinhar: o modelo de acesso real (papéis, nome do wrapper) no `rbac-reviewer`, os tiers de teste e os padrões de mock na skill de TDD, o comando de generate do client no `prisma-migration`, e a lista `opusCodaDireto` em `.claude/time-de-agentes.json` — os caminhos onde a sessão principal (Opus) coda direto, tirados das áreas sensíveis que o grill revelou (auth, segredos, banco/migrations, dependências, CI/deploy, e o que for crítico neste produto). Escrever como array JSON de padrões relativos à raiz (`"prisma/*"`, `"src/lib/auth.ts"`), espelhando a seção de área sensível do `AGENTS.md`; sem essa lista o hook global da skill `time-de-agentes` não sabe o que liberar e o projeto nasce sem a trava. O `generate.mjs` imprime cada uma com o arquivo de destino.

**Forja (`--forge github|gitlab`).** O que muda de verdade entre as forjas (comandos, flags, campos de JSON) é escrito **à mão** nas fontes, em blocos `{{#github}}…{{/github}}` e `{{#gitlab}}…{{/gitlab}}` — vale em `sections/**` e em `payload/**`, o `generate.mjs` mantém o bloco da forja escolhida e remove o outro, e o `validate.mjs` só aceita esses dois nomes de bloco em módulo. Depois disso o generate faz só a troca lexical segura no texto fora de `ops` (PR→MR com o gênero certo, "pull request"→"merge request", caminho do template); o nome do agente `PR reviewer` e do hook `pr-revisao.sh` não mudam. Os módulos de CI/deploy (doc `ops`) **não** passam por isso: ficam GitHub Actions, com nota no topo e AVISO no stdout. O `check-output` infere a forja pelo caminho do template e falha se sobrar comando de GitHub fora do `ops.md` num projeto GitLab (ou `glab` num projeto GitHub).

**Regenerar não sobrescreve**: `.claude/**` costuma ser customizado depois do init, então o generate aborta se os arquivos já existem e exige `--force` explícito — mesma guarda dos `docs/agents/`.
