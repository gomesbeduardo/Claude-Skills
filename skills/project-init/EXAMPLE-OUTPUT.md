<!-- EXEMPLO gerado por gen-example.mjs: perfil {auth,rbac,ci-cd}, <app-name>=demo-app, <deploy-provider>=Coolify, grill/domínio não preenchido. Placeholders de domínio (<ROLE_A>,<entity>) permanecem literais. Cada bloco delimitado por um banner "arquivo:" é um arquivo separado no projeto-alvo. -->

<!-- ════════════ arquivo: AGENTS.md ════════════ -->

# AGENTS.md — demo-app

Índice da doc canônica, que mora em arquivos próprios sob `docs/agents/` — cada um
carrega só quando a tarefa precisa dele.

> **Filosofia desta doc**: conceitos e decisões com ponteiros pro código real. Os blocos de
> exemplo são sementes do nascimento do projeto — convergem pra ponteiros conforme o código
> real aparece (ver "Pós-primeira-feature" no SETUP-CHECKLIST.md).

> Gerado pela skill project-init. Placeholders de domínio (`<ROLE_A>`, `<ROLE_B>`, `<entity>`, etc.) ficam
> literais de propósito — substitua pelos termos reais do domínio deste projeto antes de usar em produção.

## Índice

- [Vocabulário do domínio](docs/agents/domain-vocabulary.md) — Vocabulário do domínio
- [Stack](docs/agents/stack.md) — Stack + supply chain
- [Estrutura de pastas](docs/agents/structure.md) — Estrutura de pastas
- [Setup do projeto](docs/agents/setup.md) — Setup de um novo projeto
- [Spec antes do código](docs/agents/spec-first.md) — Spec antes do código
- [Arquitetura](docs/agents/architecture.md) — Banco de dados · Tratamento de erros · Validação Zod · Service layer · Segurança · Validação de env em boot · Cache (Next.js 16) · Autenticação · Auth helpers · Padrão de server action · Padrão de leitura server-side (Data Access Layer) · Padrão de API route · Proxy gate — default-deny /api/* · RBAC
- [Convenções de código](docs/agents/code-conventions.md) — Convenções de código
- [Convenções de UI](docs/agents/ui-conventions.md) — Convenções de UI
- [Testes](docs/agents/testing.md) — Testes
- [Git workflow](docs/agents/git-workflow.md) — Git workflow · Worktrees (fase 0 de toda tarefa de código)
- [Operações — CI/CD, deploy e qualidade](docs/agents/ops.md) — CI test.yml (test + build + deploy + auto-merge) · Cleanup pós-merge (cleanup-branch.yml) · Deploy (Docker) · Variáveis de ambiente esperadas (Repository secrets) · CI — scan de dependências e secrets

<!-- ════════════ arquivo: docs/agents/domain-vocabulary.md ════════════ -->

# Vocabulário do domínio

## Vocabulário do domínio

Tabela viva dos termos do produto — a linguagem única do projeto. Todo nome novo de entidade, papel, ator, estado ou conceito passa por aqui antes de virar código: se o termo não está na tabela, adicionar na mesma PR que o introduz.

> Preenchido pelo agente a partir do grill de descoberta (Ato 1) — não é template de campos fixos:
> o domínio pode ter 0, 1 ou N entidades, papéis, estados e conceitos. Registrar os termos REAIS
> que o grill revelou, cada um com tipo e significado.

| Termo | Tipo | Significado |
|---|---|---|
| _(termo real do grill)_ | entidade · papel · estado · conceito · deliverable | o que é + ciclo de vida em uma linha |

- Distinguir **entidade** (o que o sistema armazena/gerencia, vira tabela) de **deliverable/conceito** (o que o produto produz — pode ser um agregado, não vira tabela necessariamente).
- Termo ainda indefinido no init? Deixar linha-semente explícita (ex.: "entidade central — modelagem pendente, nome real na 1ª feature") em vez de inventar.
- Enum novo no `schema.prisma` = candidato a linha nova aqui.
- Idioma: código em inglês; termo user-facing no idioma do produto.

<!-- ════════════ arquivo: docs/agents/stack.md ════════════ -->

# Stack

> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.

## Stack

| Camada | Lib | Versão |
|---|---|---|
| Runtime | Node + pnpm | 24 / 10 |
| Framework | Next.js App Router + React | 16 / 19 |
| Estilo | Tailwind | 4 |
| DB | PostgreSQL + Prisma | 17 / 7 |
| Auth | Better Auth | 1.4 |
| Validação | Zod | 4 |
| Testes | Vitest + coverage v8 | 4 |

**Nunca usar npm ou yarn** — sempre pnpm. Lockfile é `pnpm-lock.yaml`.

**Supply chain mínimo** (`pnpm-workspace.yaml`, pnpm ≥10.26 — ideal ≥11):

```yaml
publicHoistPattern:
  - typescript

ignoreScripts: true

minimumReleaseAge: 10080 # 7 dias, em minutos (7 * 24 * 60)

blockExoticSubdeps: true
```

- `ignoreScripts: true` — bloqueia lifecycle hooks (`preinstall`, `postinstall`, etc.) do **próprio** projeto; vetor direto dos ataques de supply chain (ex: TanStack/mai-2025). A partir do pnpm v10, scripts de lifecycle de **dependências de terceiros** já são bloqueados por padrão via `allowBuilds`/`onlyBuiltDependencies` — esta chave é reforço adicional, independente disso.
- `minimumReleaseAge: 10080` — rejeita versões publicadas há menos de 7 dias (valor em **minutos**, não dias); captura a maioria dos pacotes maliciosos antes do takedown.
- `blockExoticSubdeps: true` — restringe dependências **transitivas** a fontes confiáveis (registries configurados, paths locais, links de workspace). Não bloqueia dependências **diretas** via git — isso exige revisão manual do `package.json`.

Versão mínima do pnpm: **10.26** (para ter as 4 chaves disponíveis). A partir do **pnpm v11**, `.npmrc` passa a servir só para auth/registry — todo o resto (incluindo estas 4 chaves) deve estar em `pnpm-workspace.yaml`, em camelCase.

Versões no `package.json` **sem `^` ou `~`** + `pnpm install --frozen-lockfile` = pin total via lockfile. Trade-off: `ignoreScripts` quebra pacotes com build nativo (ex: `@napi-rs/*`, `node-gyp`); instalar esses com `--ignore-scripts=false` quando necessário.

<!-- ════════════ arquivo: docs/agents/structure.md ════════════ -->

# Estrutura de pastas

> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.

## Estrutura de pastas

```
src/
  app/
    (dashboard)/          # Rotas autenticadas
      [recurso]/
        page.tsx          # Server component (faz fetch, passa props)
        page-client.tsx   # Client component (interatividade)
        actions.ts        # Server actions — writes
        queries.ts        # Server reads — self-gateado (se auth estiver ativo, ver § Padrão de leitura server-side)
        loading.tsx       # Skeleton — deve espelhar o layout real
    api/
      auth/[...all]/      # Better Auth handler
      webhooks/           # Webhooks externos
  components/
    [dominio]/            # Componentes por domínio
    ui/                   # Primitivas (shadcn)
    shared/               # EmptyState, etc.
  services/               # Lógica de negócio pura — ZERO deps de Next.js
  lib/                    # Utilitários (auth helpers, prisma, redis)
  schemas/                # Zod schemas por domínio
  workers/                # BullMQ workers (opcional)
  types/                  # Tipos de domínio
  generated/
    prisma/client/        # Client Prisma gerado (não editar)
prisma/
  schema.prisma
  migrations/             # NUNCA editar manualmente
__tests__/
  integration/            # pglite-backed, multi-tabela
  security/               # cross-cutting: secrets, error-leakage, input-validation
  smoke.test.ts
```

**Sem barrel exports** (`index.ts`) — exceto quando o domínio é uma interface de plataforma (ex: `src/services/platforms/index.ts`).

<!-- ════════════ arquivo: docs/agents/setup.md ════════════ -->

# Setup do projeto

> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.

## Setup de um novo projeto

```bash
# 1. Criar
pnpm create next-app@latest my-project --typescript --tailwind --eslint --app --src-dir

# 2. Adicionar deps core
pnpm add prisma better-auth zod
pnpm add -D vitest @vitest/coverage-v8 @vitest/ui tsx

# 3. Configurar tsconfig.json
# "paths": { "@/*": ["./src/*"] }
# "strict": true

# 4. Configurar prisma/schema.prisma (ver seção DB acima)

# 5. Docker para dev
# docker-compose.yml com postgres (+ redis se usar workers)

# 6. Dois terminais em dev
# Terminal 1: pnpm dev
# Terminal 2: pnpm dev:workers    (se usar BullMQ)
```

### Variáveis de ambiente mínimas

```env
# Sempre
DATABASE_URL=postgresql://user:pass@localhost:5432/mydb
NEXT_PUBLIC_APP_URL=http://localhost:3000
BETTER_AUTH_SECRET=<random-32-chars>
BETTER_AUTH_URL=http://localhost:3000
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

# Redis/BullMQ — opcional, só se usar workers (comentado por padrão)
# REDIS_URL=redis://localhost:6379

# Storage — opcional, só se usar R2/S3 (comentado por padrão)
# R2_ENDPOINT=
# R2_ACCESS_KEY_ID=
# R2_SECRET_ACCESS_KEY=
# R2_BUCKET_NAME=

# AI — opcional, só se usar (comentado por padrão)
# OPENAI_API_KEY=
```

### Checklist pré-primeiro-commit

- [ ] `.env.example` sem valores reais
- [ ] `.env` no `.gitignore`
- [ ] `pnpm-lock.yaml` **fora** do `.gitignore` (deve ser commitado)
- [ ] **`.gitignore` versiona o contrato de agente** — `.claude/agents/`, `.claude/commands/`, `.claude/skills/` `.claude/settings.json`, `.claude/time-de-agentes.json` (trava de quem coda o quê) e `.claude/pr-review.json` (listas do hook de PR) commitados; só worktrees e `settings.local.json` ignorados. Ignorar `.claude/` inteiro torna os review agents invisíveis em qualquer clone novo, e a doc que os descreve volta a ser órfã:

  ```gitignore
  # `.claude/*` e não `.claude/` — com a barra o git não desce no diretório
  # e as negações abaixo não valeriam
  .claude/*
  !.claude/agents/
  !.claude/commands/
  !.claude/skills/
  !.claude/settings.json
  !.claude/time-de-agentes.json
  !.claude/pr-review.json
  ```
- [ ] Prisma com `schemas = ["public"]` explícito
- [ ] Client Prisma gerado em `src/generated/` (não em `node_modules`)
- [ ] `tsconfig.json` com `"@/*": ["./src/*"]`
- [ ] `vitest.config.ts` com alias `@/` → `src/`
- [ ] `proxy.ts` (runtime nodejs) com default-deny em `/api/*`
- [ ] `loading.tsx` para toda rota que faz fetch
- [ ] `pnpm-workspace.yaml` com `ignoreScripts: true`, `minimumReleaseAge: 10080`, `blockExoticSubdeps: true` (pnpm ≥10.26)
- [ ] versões no `package.json` sem `^` ou `~` (exatas); usar `pnpm install --frozen-lockfile` em CI

<!-- ════════════ arquivo: docs/agents/spec-first.md ════════════ -->

# Spec antes do código

## Spec antes do código

Todo projeto trabalha em **SDD + TDD**: a spec define o comportamento, os testes saem dos critérios da spec (vermelho antes do verde), e o PR confere a spec item a item. O processo, o modelo de spec e o modelo de ADR moram em `docs/specs/README.md` e `docs/adr/README.md` — este módulo é o contrato; aqueles dois arquivos são o passo a passo.

### Quando há spec

Toda mudança de **comportamento** ou de **tela** começa por uma spec curta em `docs/specs/NNN-nome.md`, **aprovada pelo responsável antes de qualquer código**. A spec traz: pedido literal, problema, critérios Given/When/Then, testes de aceite, fora do escopo e perguntas abertas.

Dispensa: correção trivial (texto, typo, lint) e protótipo descartável para prancha, que nunca vai para a branch principal. Spec que muda no caminho volta para "rascunho" e é reaprovada — nunca alterada em silêncio.

Mudança visual também precisa de **prancha aprovada** (opções e capturas reais) antes do código; a revisão visual da tela contra a prancha é da sessão principal.

### Testes de aceite

Toda spec tem uma seção **Testes de aceite**: para cada critério, um ou mais casos concretos com o **dado de entrada exato** (valores, não "um registro qualquer"), a ação, o **resultado esperado exato** (número, texto, estado da tela) e o tipo de teste com o arquivo provável. Inclui casos de borda (vazio, duplicado, limite, dado antigo, erro) e pelo menos um caso que deve ser rejeitado. Quando a regra calcula ou conta, mostra a conta passo a passo.

Esses casos vão no brief do `worker`, que os transforma em testes que **falham antes do código** — o vermelho observado de cada um entra nas evidências do PR.

### Revisão básica antes do responsável

Toda spec, de quem quer que a escreva, passa pelo `reviewer-sonnet` (agente global, Sonnet, effort medium) em **modo spec** (pelo `reviewer-opus` quando a spec fixa cálculo ou regra de dado delicada) antes de ser mostrada ao responsável. Ele procura critério ambíguo, borda faltando, teste de aceite sem dado concreto, conta errada, contradição com ADR ou spec existente e regra presumida. Veredito: pronta para o responsável, pronta com ajustes, ou volta para o `spec-writer`. Depois a spec vai ao responsável, que dá a **palavra final**.

### ADR para decisão difícil de desfazer

Decisão de arquitetura ou de processo que é difícil de desfazer (banco, hospedagem, autenticação, fluxo de Git, modelo de dados) ou que direciona várias partes do código vira ADR em `docs/adr/NNNN-titulo.md` (modelo e índice em `docs/adr/README.md`). Decisão de uma tela só ou regra isolada fica na spec. ADR aceito não se reescreve: decisão que mudou gera ADR novo e marca o antigo como substituído. Antes de mudar algo que um ADR cobre, ler o ADR.

### Quem escreve

| Spec ou ADR | Quem escreve |
|---|---|
| **Só** regra de negócio, cálculo, contagem ou classificação de dado, e modelo de dados (spec ou ADR) | `spec-writer` (agente global, Fable, recurso escasso), a partir do brief com as respostas do grilling |
| Todo o resto: fluxo de tela, UI e usabilidade (texto, rótulo, ordem, espaçamento, estado vazio, atalho, foco), processo, arquitetura e escolha de lib sem regra de dado | a sessão principal, depois de grilling por modal |

Na dúvida entre os dois, o critério é o risco: se errar custa regra de negócio, cálculo ou dado, é do `spec-writer`; senão, da sessão principal (o Fable é escasso). Spec da sessão principal que cresce e passa a tocar regra, cálculo ou dado volta para o `spec-writer`. **Quem escreve a spec não implementa o que ela pede.**

**Grilling é sempre da sessão principal, por modal** (subagente não fala com o responsável): uma decisão por pergunta, com exemplo concreto e a recomendação como primeira opção, percorrendo cada ramo até não sobrar decisão presumida. As perguntas abertas que o `spec-writer` devolver voltam ao responsável por modal; a resposta nunca é presumida pela sessão.

### Antes do grilling: entender o terreno e propor caminhos

No molde do *brainstorming*: antes de perguntar, a sessão principal vê o contexto (arquivos, docs, commits recentes, issues), avalia o tamanho do pedido (pedido com subsistemas independentes vira sub-projetos, cada um com spec, plano e implementação próprios) e, quando houver mais de um caminho, mostra 2 ou 3 abordagens com prós e contras e a recomendação dela antes de fechar o desenho. Nada de código antes do desenho aprovado, por menor que pareça.

### Sincronia local × remoto, antes da spec e do plano

Antes de escrever a spec, de escrever o plano e de mostrar qualquer um ao responsável: `git fetch origin` e, para cada doc que vai ser tocado (spec, plano, PRD, ADR, README, `CLAUDE.md`), comparar com a base remota (`git log HEAD..origin/<base> -- <doc>` e `git diff HEAD origin/<base> -- <doc>`) e com as outras worktrees e branches abertas (`git worktree list`; PR com a mesma pasta em mudança). Compare também as issues da forja (`gh issue list`) com o que a spec e o plano citam: número, título, estado e forja certos. Remoto à frente ou outra branch mexendo no mesmo doc → alinhar antes (rebase, ou combinar com a outra sessão); divergência de issue → corrigir a referência ou avisar o responsável. O resultado vai no brief do `spec-writer`, que não tem shell.

### Autorrevisão antes do revisor

Quem escreveu a spec confere, na hora e sem subagente: nenhum placeholder (TBD, "tratar erros adequadamente", "igual ao item N"), consistência interna, escopo do pedido literal, e cada ambiguidade resolvida numa leitura explícita. Só então vai para a revisão básica do `reviewer-sonnet` (o `reviewer-opus` se a spec fixa cálculo ou regra de dado delicada).

### Plano depois da spec aprovada

Com a spec aprovada e a sincronia refeita, o plano sai no molde do *writing-plans*: restrições globais copiadas da spec; uma tarefa por fatia, com os arquivos (criar/editar, com linhas), os contratos de entrada e saída e os passos de TDD (teste que falha, rodar e ver falhar, código mínimo, rodar e ver passar, commit); sem placeholder. Plano grande e difícil de desfazer, ou médio com risco, passa pelo `advisor-opus` antes de liberar.

### Regra de negócio não se presume

Na dúvida sobre como algo deve contar, aparecer ou se comportar, **pergunta-se**, com um exemplo concreto e a recomendação. Se for preciso estender uma regra a um caso que ela não cobria, isso é dito explicitamente para o responsável confirmar. A spec registra o que ficou decidido e marca como pendente o que ainda é pergunta aberta.

### Critérios de aceite na primeira mensagem

Toda tarefa (não pergunta simples) abre com **critérios de aceite**: checklist binário em que cada item diz como será verificado (comando, teste, observação de UI); Given/When/Then para regra de negócio. Diz também o que fica **fora do escopo**. Os critérios vão no brief do worker ("Pronto quando"). Critério que muda no caminho é avisado, não trocado em silêncio.

### Segurar o responsável quando vem na pressa

A sessão principal segura o responsável quando ele vai com pressa: pedido de código sem spec, escopo crescendo no meio da tarefa, mudança visual sem prancha aprovada, regra de negócio presumida, "já sobe" sem conferência. Para, diz em uma frase o que falta e propõe o passo (spec, prancha, pergunta) antes de seguir.

<!-- ════════════ arquivo: docs/agents/architecture.md ════════════ -->

# Arquitetura

> Placeholders de domínio são literais de propósito — ver convenção em AGENTS.md.

> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.

## Banco de dados

### Configuração obrigatória do Prisma

```prisma
datasource db {
  provider = "postgresql"
  url      = env("DATABASE_URL")
  schemas  = ["public"]    // SEMPRE explícito — nunca assumir schema default
}

generator client {
  provider = "prisma-client"
  output   = "../src/generated/prisma/client"   // client fora do node_modules
}
```

Importar tipos de `@/generated/prisma/client`, nunca de `@prisma/client`. `multiSchema` é GA desde Prisma 6.13 — não precisa de `previewFeatures`.

### Dual-Identifier (obrigatório em todo model)

```prisma
model Foo {
  id   Int    @id @default(autoincrement())
  cuid String @unique @default(cuid())
  // ...
}
```

- `id` (INT) — chave primária, uso **interno** (joins, FKs). **Nunca expor** em URL, response ou client state.
- `cuid` — superfície externa: URLs, payloads de API, state do client.

**Disciplina de uso**:
1. Cliente manda CUID. Validar sempre com `z.cuid().parse(input)` antes de qualquer query.
2. Query inicial por CUID → capturar INT `id` no `select` → usar INT em joins/updates subsequentes.
3. API responses nunca incluem `id`. URLs sempre `cuid`.

**Por quê**: INT em FKs é ~3× mais rápido em joins. CUID na superfície não vaza métricas de negócio.

**Quando NÃO usar**: o dual-ID adiciona complexidade real (duas colunas, disciplina de conversão em toda query). Para app pequeno, sem superfície pública ou sem necessidade de esconder métricas de negócio, uma única PK CUID (ou até INT) já resolve — pular o dual-ID nesse caso.

### Migrations

- Criar nova migration: `pnpm prisma migrate dev` — **apenas em ambiente local**.
- **NUNCA** editar arquivos SQL de migration existentes.
- **NUNCA** rodar `prisma migrate dev` em staging/produção — usar `prisma migrate deploy` (CI faz isso).
- **NUNCA** `prisma migrate reset` sem confirmação explícita do responsável.

### Índices

Prisma cria índice automático em PK e `@unique`. Toda FK precisa de `@@index([fkColumn])` declarado manualmente. Outros índices só com query frequente comprovada.

## Tratamento de erros

Todo erro que cruza a fronteira para o client passa por `sanitizeError` / `withSanitize`. Mensagens cruas do Prisma vazam schema interno.

- **Server actions** — envolver com `withSanitize(fn, 'Falha ao …')`.
- **API routes** — `try/catch` com `throw sanitizeError(error, 'Falha ao …')` antes de devolver `500`.
- **Workers** — capturar, sanitizar antes de persistir `errorMessage` no job.
- **Auth errors** — `"Unauthorized"` genérico, **não** passar por `sanitizeError`.
- **Zod errors** — `formatZodError` já produz mensagens seguras.

`sanitizeError` genérico é o fallback correto, mas achatar todo erro pra uma mensagem única destrói distinção que o client precisa pra UX (ex: "não encontrado" vs "conflito" vs "sem permissão" viram o mesmo texto). Preferir uma pequena taxonomia de códigos seguros que o client pode usar em `switch`/branch:

```ts
type SafeErrorCode = 'NOT_FOUND' | 'CONFLICT' | 'VALIDATION' | 'FORBIDDEN'

export class SafeError extends Error {
  constructor(public code: SafeErrorCode, message: string) {
    super(message)
  }
}

// no handler: throw new SafeError('CONFLICT', 'Já existe um registro com esse identificador')
// sanitizeError deixa SafeError passar direto; qualquer outro erro cai no fallback genérico
```

### Implementação de referência

```ts
// src/lib/sanitize.ts
export function sanitizeError(error: unknown, fallback: string): Error {
  // SafeError já é seguro por construção — passa direto, preserva o code pro client
  if (error instanceof SafeError) return error
  // nunca vazar mensagem crua do ORM/driver pro client
  return new Error(fallback)
}

export async function withSanitize<T>(fn: () => Promise<T>, fallback: string): Promise<T> {
  try { return await fn() } catch (e) { throw sanitizeError(e, fallback) }
}

import { z } from 'zod'
export function formatZodError(e: z.ZodError): string {
  return e.issues.map(i => `${i.path.join('.')}: ${i.message}`).join('; ')
}
```

## Validação Zod

- Schemas em `src/schemas/` (um arquivo por domínio).
- Enums Prisma são source of truth. Usar `z.enum(PrismaEnumName)` importando do client gerado. **Nunca** redeclarar valores `z.enum(['<VALUE_A>', ...])` — drift garantido.
- Input schemas sempre com `.strict()` — bloqueia mass assignment.
- `z.cuid().parse(input)` antes de qualquer query que receba CUID do cliente.

## Service layer

`src/services/*` = lógica de negócio pura:
- Zero deps de Next.js (`headers()`, `cookies()`, `revalidatePath()` são proibidos aqui).
- Workers consomem os mesmos serviços que server actions — mantém comportamento idêntico.
- Workers são orquestradores finos; regra de negócio fica no serviço.

## Segurança

- `.env.example` é a baseline — apenas chaves documentadas, zero valores reais.
- Secrets só em `.env` local — nunca commitar.
- Schemas de input sempre `.strict()`.
- Erros de auth sempre `"Unauthorized"` genérico.
- Inputs do client sempre validados com Zod antes de qualquer query.
- Rate limiting em rotas mutantes de API.
- CSRF: Better Auth já cobre via cookies `SameSite=Lax/Strict` + validação de origin nos próprios endpoints. Server actions são POST same-origin — a combinação já é a baseline; não depender de header customizado (`X-Requested-With` é spoofável em alguns fluxos e redundante com `SameSite`). Só adicionar token CSRF explícito se expor endpoint mutante non-same-origin.

## Validação de env em boot

`process.env` não tem type-safety nem garantia de presença — uma env var faltando ou malformada só quebra em runtime, geralmente no meio de uma request, longe do sinal de erro. Validar tudo **uma vez, no boot**, com um schema Zod: se algo estiver errado, o processo nem sobe.

- Um único arquivo, `src/env.ts`, com o schema + `parse` no top-level do módulo (roda no import, não sob demanda).
- **Nunca** ler `process.env.X` direto no resto do código — sempre importar `env` de `src/env.ts`. `process.env` cru não tem os tipos nem a validação.
- Separar explicitamente vars server-only das `NEXT_PUBLIC_*` (expostas ao client) — misturar os dois blocos no mesmo schema já documenta o boundary errado.

```ts
// src/env.ts
import { z } from 'zod'

const envSchema = z.object({
  // server-only — nunca prefixar com NEXT_PUBLIC_
  DATABASE_URL: z.url(),
  BETTER_AUTH_SECRET: z.string().min(32),
  BETTER_AUTH_URL: z.url(),

  // client-safe — só o que precisa estar no bundle do browser
  NEXT_PUBLIC_APP_URL: z.url(),
})

// parse no import — falha o boot inteiro se algo estiver faltando/malformado,
// em vez de falhar em runtime dentro de uma request
export const env = envSchema.parse(process.env)
```

- Erro de `.parse()` no boot já vem com a lista completa de campos inválidos (Zod agrega, não para no primeiro) — bem mais rápido de diagnosticar que um `undefined` surgindo três camadas dentro de um handler.
- Novo env var: adicionar ao schema é o próprio checklist — se esquecer de setar no `.env`/secrets do provedor, o boot já avisa antes do primeiro deploy.

## Cache (Next.js 16)

Modelo do Next.js 16: **nada é cacheado por padrão** — nem `fetch`, nem componente, nem função. Cache é sempre **opt-in explícito** via a diretiva `'use cache'`. Isso inverte o modelo antigo (App Router pré-16, onde `fetch` cacheava por padrão e era preciso opt-out); tratar cache como comportamento implícito nesta stack é assumir premissa errada.

**Pré-requisito**: `'use cache'` exige habilitar Cache Components no `next.config.ts` (`cacheComponents: true`) — sem isso a diretiva erra em build/runtime.

- Marcar `'use cache'` no topo de uma função server-only (ou componente server) que faz uma leitura cara e cuja saída pode ser reaproveitada por outras requests/usuários.
- `cacheLife(...)` (de `next/cache`) define por quanto tempo a entrada vive — perfis nomeados (`'hours'`, `'days'`, etc.) ou objeto customizado (`{ stale, revalidate, expire }`).
- `cacheTag('<entity>')` (também de `next/cache`) etiqueta a entrada; invalidação é via `revalidateTag('<entity>')`, chamado **na mesma server action que já chama `revalidatePath`** (ver `protected-action`, quando auth estiver ativo) — os dois cobrem alvos diferentes (path do router vs tag do cache de dados) e normalmente andam juntos na mesma mutação.

```ts
// src/services/<entity>.ts
import { cacheLife, cacheTag } from 'next/cache'

export async function listPublicEntities() {
  'use cache'
  cacheLife('hours')
  cacheTag('<entity>')

  return db.<entity>.findMany({ where: { public: true } })
}
```

```ts
// dentro da mesma server action que já revalida o path (ver protected-action, quando auth estiver ativo)
import { revalidateTag } from 'next/cache'

revalidateTag('<entity>')
```

**Trade-off importante**: cache é por definição compartilhado entre quem bate na mesma chave — bom para leitura pública/agregada, **perigoso** para dado por-usuário autenticado (session, saldo, dashboard privado). Não colocar `'use cache'` em nada que dependa de `headers()`/`cookies()`/identidade do usuário sem antes isolar a chave por esse identificador (e mesmo assim, considerar se vale o risco vs. simplesmente não cachear). Regra prática: cachear leitura pública/agnóstica de usuário; nunca cachear por padrão o que já passa por `protectedAction`/`requireAuthUser`.

## Autenticação

Better Auth com adapter Prisma. Endpoints em `src/app/api/auth/[...all]/route.ts`. Config em `src/lib/auth.ts`.

- Google OAuth + email/senha com verificação obrigatória (`requireEmailVerification: true`).
- `advanced.database.generateId: 'serial'` — tabelas de auth usam INT id (coerente com o dual-ID).

Checagem de sessão e regra de erro invariante: ver § Auth helpers (módulo helpers-auth).

Proxy gate (defense-in-depth em `/api/*`, runtime nodejs): ver § Proxy gate — default-deny /api/* (módulo proxy-edge-gate).

**Layout NUNCA é a checagem autoritativa.** No App Router, layout e page renderizam de forma **concorrente** — a query da page executa mesmo que o layout fosse redirecionar. Em soft-navigation, o client pode pedir só o segmento que mudou: uma requisição RSC forjada (header `Next-Router-State-Tree` apontando direto pro leaf) faz o servidor renderizar **só a page, sem executar o layout pai**. `requireRole`/`redirect()` em `layout.tsx` é defesa-em-profundidade + composição de UI (esconder tabs/links) — a checagem que sempre roda vive na função que toca o dado.

## Auth helpers

**Checagem de sessão** — mesma em todo lugar: `auth.api.getSession({ headers })`. O que muda é a fonte:

- **Server actions** — `requireAuthUser()` / `requireAuthSession()` de `src/lib/auth-helpers.ts`. Chama `auth.api.getSession({ headers: await headers() })`. Lança `"Unauthorized"` genérico em qualquer falha.
- **API routes** — `auth.api.getSession({ headers: req.headers })` inline.
- **RSC pages / leitura de dado (`queries.ts`)** — a própria função de dado resolve identidade internamente (`requireAuthUser()` + `requireAccess()`), nunca a page ou o layout que a chama. Ver § Padrão de leitura server-side (Data Access Layer).

**Regra de erro invariante**: auth falha sempre com `"Unauthorized"`. Nunca vazar se usuário existe, se sessão expirou, ou se faltou permissão.

**Reference implementation**:

```ts
// src/lib/auth-helpers.ts
import 'server-only'
import { headers } from 'next/headers'
import { auth } from '@/lib/auth'

export async function requireAuthUser(): Promise<number> {
  const session = await auth.api.getSession({ headers: await headers() })
  if (!session) throw new Error('Unauthorized')   // erro invariante genérico
  return session.user.id as unknown as number
}

// gate único: { entity, cuid, roles? } por-entidade | { role: [...] } flat.
// implementação real depende do schema de roles do projeto (placeholder <ROLE_A>).
export async function requireAccess(
  userId: number,
  opts: { entity: string; cuid: string; roles?: string[] } | { role: string[] }
): Promise<{ identity: { role: string }; [k: string]: unknown }> {
  // 1. resolver identidade/role do userId no banco (nunca do token)
  // 2. se 'role' in opts -> gate flat; senão resolver entidade por cuid + checar roles
  // 3. falha -> throw new Error('Unauthorized')
  throw new Error('implementar conforme schema de roles do projeto')
}
```

## Padrão de server action

Usar wrapper `protectedAction()` de `src/lib/protected-action.ts`:

```ts
export const createFoo = protectedAction({
  input: FooSchema,                                       // sempre .strict()
  scope: { entity: '<entity>', cuid: (i) => i.<entity>Cuid },
  errorMessage: 'Falha ao criar foo',
  handler: async ({ userId, identity, input, project }) => {
    // handler recebe contexto já autorizado
    // sem necessidade de checagem de auth aqui
    revalidatePath('/foo')
  },
});
```

**Opções de `scope`**:
- Sem `scope` — só rejeita não-autenticado.
- `role: ['<ROLE_A>']` (não-scoped) — gate plano de role, sem entidade. Para actions globais (ex: `createFoo`).
- `scope.entity: '<entity>'` — CUID direto de uma entidade.
- Outras entities (recursos aninhados a uma entidade-pai, ex: `<entity>`) — resolvidas para a entidade dona.

**Client sempre usa `try/catch`**:
```ts
try {
  await createFoo(input)
  toast.success('Criado com sucesso')
} catch (error) {
  toast.error(error instanceof Error ? error.message : 'Erro desconhecido')
}
```

Dentro de um `<form>`, `useActionState` resolve pending/erro de forma mais idiomática que `try/catch` manual — o wrapper acima ainda funciona como action passada pro `useActionState`, só muda quem lê o resultado.

**Reference implementation**:

```ts
// src/lib/protected-action.ts
import 'server-only'
import { z } from 'zod'
import { requireAuthUser, requireAccess } from '@/lib/auth-helpers'
import { sanitizeError } from '@/lib/sanitize'

type Scope =
  | { entity: string; cuid: (input: unknown) => string; roles?: string[] }
  | { role: string[] }

export function protectedAction<Schema extends z.ZodType, Result>(config: {
  input: Schema
  scope?: Scope
  errorMessage: string
  handler: (ctx: { userId: number; identity: { role: string }; input: z.infer<Schema> } & Record<string, unknown>) => Promise<Result>
}) {
  return async (rawInput: unknown): Promise<Result> => {
    try {
      // 1. identidade — nunca confiar em nada que venha do client
      const userId = await requireAuthUser()

      // 2. input — .strict() bloqueia mass assignment; parse ANTES de tocar o scope
      const input = config.input.parse(rawInput)

      // 3. autorização — resolvida a partir do banco, nunca do token
      let authorized: { identity: { role: string }; [k: string]: unknown } = { identity: { role: '' } }
      if (config.scope) {
        authorized = 'role' in config.scope
          ? await requireAccess(userId, { role: config.scope.role })
          : await requireAccess(userId, {
              entity: config.scope.entity,
              cuid: config.scope.cuid(input),
              roles: config.scope.roles,
            })
      }

      // 4. handler só roda com contexto já autorizado — sem checagem de auth dentro dele
      return await config.handler({ userId, ...authorized, input })
    } catch (error) {
      // erro de auth é invariante ("Unauthorized") e não passa por sanitizeError;
      // qualquer outra falha (DB, lógica) é sanitizada antes de cruzar pro client
      if (error instanceof Error && error.message === 'Unauthorized') throw error
      throw sanitizeError(error, config.errorMessage)
    }
  }
}
```

## Padrão de leitura server-side (Data Access Layer self-resolving)

Toda função que lê dado não-público (`queries.ts`, chamada por RSC page) resolve identidade e autorização **dentro de si mesma** — nunca confia em quem chamou (page, layout, outro service). É o análogo de `protectedAction` pro lado de leitura.

```ts
import 'server-only'
import { requireAuthUser, requireAccess } from '@/lib/auth-helpers'

// scoped a uma entidade — lança erro de domínio; a page mapeia pra notFound() (anti-enumeração)
export async function get<Entity>Overview(cuid: string) {
  const userId = await requireAuthUser()
  const { identity, project } = await requireAccess(userId, { entity: 'project', cuid })
  // ...select DTO; usar identity.<role> pra data-min condicional (ex: campo só-<ROLE_A>)
}

// role-flat (sem entidade) — lança "Unauthorized" → error boundary
export async function get<Entity>List(/* ... */) {
  const userId = await requireAuthUser()
  await requireAccess(userId, { role: ['<ROLE_A>'] })
  // ...
}
```

**Regras**:
1. Caller (page, outro RSC) passa **só** cuid/args de negócio — nunca `userType`/identity resolvido por fora.
2. `requireAccess(userId, opts)` é a façade única: `{ entity, cuid, roles? }` pra gate 3-tier por-entidade, `{ role: [...], owner? }` pra gate flat. Compõe sobre as mesmas primitivas usadas por `protectedAction`.
3. A page de entidade mantém só o `try/catch → notFound()` fino — não repete a checagem que a função de dado já faz.
4. **Nenhuma dessas funções pode ser importada por `src/services/*` ou workers** — depende de `headers()` do request, quebra fora de request.

### Enforcement estrutural (recomendado a partir de ~10 rotas)

Teste que faz glob por import de `@/lib/prisma` sob `src/app/**`, excluindo `actions.ts` (gated por `protectedAction`), `route.ts` (gated inline) e `*.test.*`. Todo arquivo restante que toca DB **deve** importar um auth-helper (`requireAccess`/`requireAuthUser`). Pega arquivo novo que esquece o gate, seja qual for o nome — mais robusto que revisão manual por nome de arquivo. Em codebase existente com débito acumulado, introduzir com **allowlist inicial** (padrão ratchet, igual `quality-baseline`) que encolhe conforme os arquivos são gateados.

## Padrão de API route

```ts
export async function GET(req: Request, { params }: { params: { cuid: string } }) {
  const session = await auth.api.getSession({ headers: req.headers })
  if (!session) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  
  const cuid = z.cuid().parse(params.cuid)   // validar antes de qualquer query
  const data = await prisma.foo.findUnique({ where: { cuid }, select: { cuid: true, ... } })
  if (!data) return NextResponse.json({ error: 'Not found' }, { status: 404 })
  
  return NextResponse.json(data)  // nunca incluir id INT
}
```

## Proxy gate (runtime nodejs)

**Proxy gate (defense-in-depth)**: `src/proxy.ts` aplica default-deny em `/api/*` antes de qualquer handler — verifica presença/assinatura do cookie sem hit no DB. O handler ainda valida de verdade com `getSession`. Exceções: `/api/auth/*`, `/api/webhooks/*`, `/api/health`.

**Runtime**: `proxy.ts` roda em **nodejs, não edge** — o Next 16 removeu suporte a edge runtime nesse arquivo (era `middleware.ts`/edge antes; agora é `proxy.ts`/`proxy`, runtime nodejs-only). Se o projeto genuinamente precisa de edge runtime, `proxy.ts` não entrega isso.

**Reference implementation**:

```ts
// src/proxy.ts — proxy gate default-deny em /api/*, runtime nodejs. Defense-in-depth:
// checa presença/assinatura do cookie SEM hit no DB; handler ainda valida com getSession.
import { NextResponse, type NextRequest } from 'next/server'
const PUBLIC = [/^\/api\/auth\//, /^\/api\/webhooks\//, /^\/api\/health$/]
export function proxy(req: NextRequest) {
  const { pathname } = req.nextUrl
  if (!pathname.startsWith('/api/')) return NextResponse.next()
  if (PUBLIC.some(re => re.test(pathname))) return NextResponse.next()
  const cookie = req.cookies.get('better-auth.session_token')   // ajustar nome ao projeto
  if (!cookie) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  return NextResponse.next()
}
export const config = { matcher: ['/api/:path*'] }
```

## RBAC

O role do usuário mora **no banco**, não no token — não pode ser forjado.

**Default de mutação = default-deny.** `protectedAction` aplica um role restrito (`roles: ['<ROLE_A>']`) automaticamente quando não há `roles:` explícito — esquecer de configurar é seguro.

Para liberar a outros tiers, `roles:` explícito:
```ts
scope: { entity: '<entity>', cuid: (i) => i.entityCuid, roles: ['<ROLE_A>', '<ROLE_B>'] }
```

O conjunto de roles e a hierarquia de acesso (quem vê o quê) são específicos de cada projeto — modelar como enum no schema, resolver sempre a partir do banco a cada checagem, nunca aceitar role vindo do token/sessão do client.

<!-- ════════════ arquivo: docs/agents/code-conventions.md ════════════ -->

# Convenções de código

> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.

## Convenções de código

### Imports

- Sempre `@/*` para `src/*`. Nunca caminhos relativos (`../../lib/foo` → `@/lib/foo`).
- Tipos Prisma de `@/generated/prisma/client`.

### Naming

- Arquivos: `kebab-case.tsx/ts`. Dialogs: `{action}-{entity}-dialog.tsx`. Writes: `actions.ts`. Reads: `queries.ts`. Handlers: `route.ts`.
- Funções: descrever o que faz, não como. `getAccessible<Entity>s()` > `getAccessible<Entity>sWhereClause()`.
- Componentes/types: `PascalCase`. Variáveis/funções: `camelCase`.

### Colors / Design tokens

Nunca usar `oklch()`, hex, `rgb()` ou cor literal em JSX/CSS. Só tokens via classes Tailwind: `bg-primary`, `text-muted-foreground`, `border-border`, `bg-card`, etc. Se precisar de tom novo, adicionar ao `globals.css`.

### Proveniência (registros criados por humano vs sistema)

Quando um model pode ser criado por workers, webhooks ou automações (além de humanos), usar:
```prisma
createdById Int?         // null quando source != USER
createdBy   User?        @relation(...)
source      RecordSource @default(USER)
sourceRef   String?      // "worker:job-name", "webhook:<provider>", "<tool>:<ref>"
```
Invariante: `source = USER ⟺ createdById != null`. Se o registro só faz sentido criado por humano, manter `User` direto NOT NULL.

<!-- ════════════ arquivo: docs/agents/ui-conventions.md ════════════ -->

# Convenções de UI

## Convenções de UI

### Design system obrigatório

Todo componente de tela novo ou alterado usa o **design system do projeto**: os **componentes prontos** (os que moram na pasta de componentes do DS — num projeto shadcn, `src/components/ui`) e os **tokens** de cor, tipografia, espaçamento e sombra. Nada de controle nativo estilizado à mão (`<select>`, `<button>`, `<input>` com classes próprias) quando o DS tem o componente equivalente, e nada de cor ou tamanho literal (`#fff`, `rgb()`, `13px`) quando o DS tem token. Se falta o componente ou o token, a falta é levada ao responsável — o componente entra no DS, não é improvisado na tela.

Qual DS e quais tokens este projeto usa é uma decisão de nascimento: registrar aqui (e no ADR de INIT) o nome do DS, onde os componentes e os tokens moram e como acrescentar um novo. Os briefs de `worker` citam o DS e os componentes a usar; a revisão do diff (`reviewer-opus` na fatia, `pr-reviewer` no fim) confere isso antes do merge.

### Revisão visual

Os revisores (`reviewer-sonnet`, `reviewer-opus` e `pr-reviewer`) leem código e não veem a tela, então a **revisão visual é da sessão principal**: em mudança de UI, abrir o dev server, tirar o screenshot e conferir contra a **prancha aprovada** e contra o design system, **antes** de pedir o code review. O screenshot pode ir no brief do revisor para ele conferir algo junto. Mudança visual sem prancha aprovada não começa (ver `docs/agents/spec-first.md`).

### Loading states

Toda rota que faz fetch tem `loading.tsx` com `<Skeleton />`. O skeleton **espelha a estrutura real** (mesmo layout, número de elementos, nesting). Quando alterar estrutura de página, atualizar `loading.tsx` no mesmo commit.

### Pending / async

Para formulário ligado a server action, o padrão idiomático React 19 é `useActionState` (estado + pending do form) e, no botão de submit aninhado, `useFormStatus` — evita fio manual de `isPending` espalhado pelo componente. Botão de submit mostra `<Loader2 className="animate-spin" />` enquanto `pending` for `true`.

Para ação disparada fora de um form (ex: botão solto chamando server action via `useTransition`), `isPending` manual + `disabled={isPending}` continua válido.

### `cursor-pointer`

Todo elemento interativo renderiza com `cursor-pointer`. Compor em cima de `Button` resolve por padrão. Quando custom for inevitável, adicionar explícito.

### Dialog vs AlertDialog

- `AlertDialog` — não fecha por Esc/click-fora. Usar quando fechar acidentalmente é ruim (confirmar delete, cancelar operação em andamento).
- `Dialog` — fecha por Esc/click-fora. Modal genérico (criar/editar entidade).

### Empty states

Nunca `<p>Nenhum resultado</p>` solto. Usar componente `<EmptyState />` com ícone, título, descrição e action button opcional.

<!-- ════════════ arquivo: docs/agents/testing.md ════════════ -->

# Testes

## Testes

### Escolher a camada certa

**Integration test (pglite + Prisma real)** — default para qualquer coisa que toca o banco. Mockar o ORM testa o mock, não o comportamento — é o antipattern clássico que passa verde com uma query real quebrada. Usar sempre que QUALQUER for verdade:
1. Operação em transação multi-tabela.
2. Query depende de JOIN, `include` aninhado, `groupBy`, agregação.
3. Path exercita constraint (unique, FK, NOT NULL).
4. Atomic claim ou race condition.
5. State machine que muta + lê de volta no mesmo fluxo.

**Unit test (Prisma mockado)** — reservado para lógica **sem** DB: validação (Zod), funções puras, branch/auth-guard onde a chamada ao banco é irrelevante pro que está sendo testado. Rápido, mas não substitui integration quando a query importa.

**E2E (Playwright)** — golden path comercial ponta-a-ponta, RBAC observado pelo usuário.

### Cobertura mínima por arquivo

**`actions.ts`** — cobrir obrigatoriamente:
1. Auth é chamado **antes** de qualquer side effect.
2. Cada `<role>` rejeitado lança erro apropriado.
3. Schema rejeita input inválido e campos extras (`.strict()`).
4. Happy path: args corretos, `revalidatePath` correto, shape de resposta sem `id`.

**`route.ts`** — cobrir: sem sessão → 401; input inválido → 400; RBAC → 403/404; happy path sem `id` exposto.

**Workers** — cobrir: happy path, cancelamento via flag Redis, shutdown graceful, falha de provedor externo.

### Convenções de teste

- Arquivos: `*.test.ts` (nunca `*.spec.ts` — excluído do Vitest por convenção).
- `vi.mock(...)` **antes** de qualquer import do código sob teste (Vitest hoists mocks).
- `beforeEach(() => vi.clearAllMocks())` em toda suite.
- Mocks tipados: `vi.mocked(fn).mockResolvedValue(...)` — não usar `as any` em produção.
- Descrições em PT-BR são aceitas. `it` descreve comportamento, não implementação.

<!-- ════════════ arquivo: docs/agents/git-workflow.md ════════════ -->

# Git workflow

> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.

## Git workflow

```
feature/<nome>  →  PR → staging  →  merge  →  draft PR staging → main  →  merge
                       ↓                          ↓
                  CI obrigatório            CI obrigatório
                  + review opcional         + 1 review obrigatório
                       ↓                          ↓
                 staging env                  produção
```

**Regras**:
- Nunca commitar nem dar push direto em `staging` ou `main`: o trabalho vai numa branch própria (livre para push) e entra na `staging` por **PR**; a `main` só recebe PR vindo da `staging`.
- **Feature branch sempre a partir de `staging`** (não de `main`).
- Toda tarefa que toca código roda em **worktree dedicada**, criada pelo gerenciador de worktrees do ambiente — ver § seguinte.
- PR `feature → staging` para testar no ambiente real. Auto-merge quando CI verde.
- PR `staging → main` mantido como **draft** acumulando features validadas em staging. Promove pra ready quando o lote está pronto pra produção.
- CI bloqueia merge se falhar (lint + typecheck + unit tests).
- **Quality gate** (workflow `quality.yml` independente) compara baseline vs PR; enforcement via branch protection (GH Pro/Enterprise) ou via cross-workflow poll no auto-merge job (GH Free workaround, se o módulo quality-gate estiver ativo, ver § Quality gate). Sem enforcement, gate é informativo.

**Pré-PR local**: `pnpm check && pnpm typecheck && pnpm test`. Quando paths tocados requerem, rodar review agents conforme matrix (se o módulo review-agents / agent-tooling estiver ativo, ver § Review agents).

**Commits**: Conventional Commits — `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`. Atômicos, sem refactor não-relacionado misturado.

**Atribuição**: o commit termina com o trailer padrão do Git, e só ele:

```
Co-Authored-By: Claude <noreply@anthropic.com>
```

Nunca `Claude-Session:`, link de sessão nem "🤖 Generated with Claude Code", em commit, corpo de PR ou comentário. Vale também para o brief de `worker` (diga exatamente qual trailer usar).

**Padrão de PR**: escrito para quem não acompanhou o trabalho, sem jargão interno, cada código citado (spec 003, ADR 0002, #71) com uma cláusula dizendo o que é. Título em Conventional Commits. O corpo segue `.github/pull_request_template.md`, com estas oito seções, nesta ordem:

1. `## Contexto` — o problema e por que agora; links para a spec, o ADR e a issue.
2. `## O que mudou` — cada comportamento ou arquivo numa linha, com o antes e o depois em linguagem simples.
3. `## Como testar` — passos reproduzíveis por outra pessoa (comandos, dados de teste, tela e clique).
4. `## Evidências` — saída dos testes (o vermelho antes do verde de cada fatia), lint/typecheck/build, screenshot antes e depois quando muda tela.
5. `## Riscos e rollback` — o que pode quebrar (dados, compatibilidade, outras telas) e como reverter.
6. `## Fora do escopo` — o que ficou de fora de propósito.
7. `## Revisão` — a linha `- PR reviewer (Fable): **<veredito>**` (`(Opus)` quando a revisão final foi do `reviewer-opus`, em PR de risco comum) com UM valor em negrito (aprovado, aprovado com ajustes, bloqueado ou dispensado), o resumo (o que mudou, onde, por quê), a **tabela de achados** (gravidade crítico/alto/médio/baixo, eixo Padrões ou Spec, `arquivo:linha`, problema e o que foi feito), as recomendações (os baixos), o loop de correção (quantas voltas) e a revisão humana (rótulo `revisado-por-humano`, só do responsável, para PR importante). Os selos por revisor (`revisado-por-fable`, `revisado-por-opus`, `revisado-por-sonnet`, `revisado-por-codex`) são postos pela sessão principal depois de abrir e **não liberam merge**.
8. `## Checklist` — spec conferida item a item, testes novos, portões verdes, design system, docs atualizadas.

Depois de abrir e pôr os selos, a sessão principal **comenta no PR** a lista de mudanças na forja (branch, PR aberto, fechado ou com a base trocada, rótulo criado ou posto, proteção, variável; uma linha cada, com o link) com `gh pr comment N --body-file F`, e repete a lista no relatório ao responsável. Não vai no corpo, porque os selos entram depois dele.

O corpo **termina** com a linha "Desenvolvido com apoio do Claude Code." (sem emoji, sem link). Com o toggle `agent-tooling`, o hook global `pr-revisao.sh` nega a abertura do PR sem as seções Contexto, O que mudou, Como testar, Riscos e Revisão ou sem o veredito, e nega o merge de PR importante sem o rótulo `revisado-por-humano` (ver `docs/agents/agent-workflow.md`).

## Worktrees (fase 0 de toda tarefa de código)

Worktree dedicada é o **primeiro passo de qualquer tarefa que toque código** — antes da primeira edição de arquivo, sempre. Isola a working tree quando outros agentes/processos trabalham em paralelo e mantém a raiz limpa.

A regra é da **fase**, não de uma skill ou ferramenta específica: qualquer fluxo que chegue à edição de código herda isso, inclusive um que entre no projeto depois desta linha ser escrita. Não amarre a regra a uma lista de skills — a lista envelhece e o furo passa despercebido.

### Quem cria

Quem cria, bootstrapa e remove worktree é o **gerenciador de worktrees do ambiente** (o app/CLI que orquestra os agentes) — não `git worktree add` na mão, que nasce fora do rastreio e sem bootstrap. Duas formas:

- **Padrão — criar já com o agente dentro.** Vale mesmo quando é você que vai conduzir o trabalho: o terminal criado pelo gerenciador nasce vinculado à worktree, então UI e diretório concordam.
- **Exceção — criar vazia e mover a sessão pra dentro.** Só quando o contexto da conversa em curso é caro de perder. Custo: o vínculo da aba é definido na criação e normalmente **não** dá pra mudar depois — a aba continua agrupada no workspace de origem, enquanto git e os comandos que resolvem por diretório já apontam pra worktree certa.

Três coisas devem ser **config do repo no gerenciador**, não argumento digitado a cada vez:

| Config | Valor | Por quê |
| --- | --- | --- |
| base ref | tronco de integração, do remoto (`origin/<tronco>`) | branchar do tronco evita conflito sistemático no PR; do remoto evita partir de base velha |
| nome da branch | gerado na criação | não renomear depois: cleanup e card da tarefa casam por nome de branch |
| hook de setup | `./scripts/setup-worktree.sh` | bootstrap sem passo manual (abaixo) |

**Atenção ao nome gerado:** gerenciadores costumam prefixar a branch (ex.: `<git-username>/<nome-da-worktree>`). Se o auto-delete remoto filtrar por prefixo (`feature/*`, `fix/*`…), ele para de casar e deixa de deletar em silêncio — ver § `cleanup-branch.yml`, que usa lista de protegidas em vez de lista de prefixos justamente por isso.

### Bootstrap

Worktree nova não tem `.env*` (gitignored — não vem na branch), nem `node_modules`, nem artefato gerado (client do ORM). O script abaixo resolve os três, é idempotente e **não precisa de edição por projeto**: detecta o que o repo tem. Crie como `scripts/setup-worktree.sh`, `chmod +x`, e aponte o hook de setup do gerenciador pra ele.

```bash
#!/usr/bin/env bash
# Bootstrap de worktree: copia env do checkout principal, instala deps e gera artefatos.
# Idempotente. Rodar de dentro da worktree: ./scripts/setup-worktree.sh
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
cd "$root"

# O primeiro entry de `git worktree list --porcelain` é sempre o checkout principal.
main="$(git worktree list --porcelain | awk '/^worktree /{print substr($0,10); exit}')"

if [ "$main" != "$root" ]; then
  for src in "$main"/.env*; do
    [ -e "$src" ] || continue
    case "$(basename "$src")" in *.example | *.sample | *.template) continue ;; esac
    dst="$root/$(basename "$src")"
    [ -e "$dst" ] || { cp "$src" "$dst"; echo "[setup] copiado $(basename "$src")"; }
  done
fi

# Gerenciador de pacotes pelo lockfile — install determinístico, cache primeiro.
if [ -f pnpm-lock.yaml ]; then
  pm=pnpm; install=(pnpm install --frozen-lockfile --prefer-offline); exec_=(pnpm exec); run=(pnpm run)
elif [ -f package-lock.json ]; then
  pm=npm; install=(npm ci); exec_=(npm exec --); run=(npm run)
elif [ -f yarn.lock ]; then
  pm=yarn; install=(yarn install --immutable); exec_=(yarn exec); run=(yarn run)
elif [ -f bun.lockb ]; then
  pm=bun; install=(bun install --frozen-lockfile); exec_=(bun x); run=(bun run)
else
  pm=""
fi

if [ -n "$pm" ]; then
  echo "[setup] ${install[*]}"
  "${install[@]}"
elif [ -f package.json ]; then
  echo "[setup] package.json sem lockfile — install pulado, rode na mão" >&2
fi

# Artefatos gerados: só o que o repo realmente tem.
if [ -n "$pm" ] && [ -f prisma/schema.prisma ]; then
  echo "[setup] prisma generate"
  "${exec_[@]}" prisma generate
fi

# Heurística simples: se existe script "typecheck", vale como smoke test do bootstrap.
if [ -n "$pm" ] && [ -f package.json ] && grep -q '"typecheck"' package.json; then
  echo "[setup] typecheck"
  "${run[@]}" typecheck
fi

echo "[setup] pronto."
```

**Ordem obrigatória dentro de worktree nova.** O setup roda em processo próprio e o agente pode arrancar **antes** de ele terminar. Primeiro confirme que o setup terminou (processo/aba encerrado), só então valide:

```bash
test -d node_modules && test -f .env || ./scripts/setup-worktree.sh
```

Invertido, o segundo comando dispara um install concorrente sobre o primeiro e sobra `node_modules` pela metade. E **não use presença de arquivo como prova de conclusão**: `node_modules`, `.env` e o artefato gerado aparecem antes do último passo do script.

**Otimização de install** — adicionar ao `pnpm-workspace.yaml`:

```yaml
packages:
  - "."
nodeLinker: "node-modules"
enableGlobalVirtualStore: true # symlinks pro store global — worktrees subsequentes são quase instantâneos
```

### Limpeza

Remoção é do gerenciador — apaga pasta, branch e card num passo. Duas guardas: checar `git status --porcelain` da worktree antes (o modo forçado não pergunta e descarta trabalho não commitado) e **nunca** rodar de dentro da worktree que vai ser removida. Cleanup em lote de worktrees + branches locais com PR já mergeado: § Cleanup pós-merge (módulo `cleanup-merged`, se ativo).

### Caveats

- Não rodar Docker em worktrees — Postgres/Redis ficam compartilhados via raiz.
- Workers rodam na raiz — não duplicar processo.
- `pnpm dev` em worktree funciona, mas a porta pode estar ocupada pela raiz.
- Flag `enableGlobalVirtualStore` é experimental no pnpm. Se quebrar build, remover e reinstalar volta ao estado anterior.

### Fallback manual

**Sem gerenciador o fluxo continua** — o que se perde é conveniência, não a capacidade de trabalhar. Vale separar as camadas:

| Camada | Depende do gerenciador? |
| --- | --- |
| As regras (worktree é fase 0, base = tronco remoto, esperar bootstrap, guardas da limpeza) | não — são decisões, valem em qualquer ferramenta |
| `scripts/setup-worktree.sh` | não — é bash + git puro, versionado no repo; roda por hook ou na mão |
| Comandos de criar/entrar/remover/marcar estado | **sim** — é a única camada acoplada, e mora num arquivo só |
| Card, board, lineage, agente nascendo dentro da worktree, execução automática do hook | sim — é o que você abre mão |

Numa máquina sem o gerenciador, o bootstrap deixa de ser automático (você roda o script) e o nome da branch passa a ser seu (`<tipo>/<kebab>`). Por isso o auto-delete remoto filtra por **protegidas**, não por prefixo: aceita os dois padrões de nome ao mesmo tempo, de máquinas diferentes, sem tocar em CI. A ordem obrigatória do bootstrap também deixa de ser risco — rodando na mão, o script é síncrono e não há corrida.

Comandos:

```bash
git worktree add .claude/worktrees/<nome> -b <tipo>/<kebab> origin/<tronco>
cd .claude/worktrees/<nome>
./scripts/setup-worktree.sh
git worktree remove .claude/worktrees/<nome>   # + git branch -D <branch>
```

Worktree criada assim fica **fora** do gerenciador: sem card, sem rastreio, e a limpeza automática não a conhece. Use como exceção e avise o time.

<!-- ════════════ arquivo: docs/agents/ops.md ════════════ -->

# Operações — CI/CD, deploy e qualidade

> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.

## `test.yml` — test + build + deploy + auto-merge com Quality Gate enforcement

```yaml
name: Test

# NOTA: o gate de qualidade vive em .github/workflows/quality.yml (independente).
# Enforcement acontece via auto-merge job abaixo (step "Wait for Quality Gate workflow"):
# poll de gh run list até quality.yml completar; bloqueia merge se conclusion != success.
# Workaround pra GH Free (sem branch protection em repo privado).

on:
  pull_request:
  push:
    branches: [main, staging]
  workflow_dispatch:
    inputs:
      force_deploy:
        description: 'Force build + deploy mesmo sem mudanças em runtime files'
        type: boolean
        default: false

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

jobs:
  changes:
    name: Detect runtime changes
    runs-on: ubuntu-latest
    permissions:
      pull-requests: read
      contents: read
    outputs:
      runtime: ${{ steps.filter.outputs.runtime }}
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      # Filter detecta se a PR ou o push tocou em arquivo runtime-relevante.
      # OR-inclusivo: deploya se QUALQUER path do filtro mudou.
      # Default: se nada da lista mudou, pula build + deploy (docs, CI, skills, scripts, tests).
      - name: Filter changed paths
        id: filter
        uses: dorny/paths-filter@v3
        with:
          filters: |
            runtime:
              - 'src/**'
              - 'prisma/schema.prisma'
              - 'prisma/migrations/**'
              - 'prisma/seed*.ts'
              - 'prisma.config.ts'
              - 'package.json'
              - 'pnpm-lock.yaml'
              - 'public/**'
              - 'next.config.*'
              - 'tsconfig.json'
              - 'tsconfig.*.json'
              - 'Dockerfile'
              - 'docker-entrypoint*'
              - 'tailwind.config.*'
              - 'postcss.config.*'

  test:
    name: Lint, typecheck, unit tests
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup pnpm
        uses: pnpm/action-setup@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 24
          cache: pnpm

      - name: Install dependencies
        run: pnpm install --frozen-lockfile

      - name: Generate Prisma client
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/dummy
        run: pnpm prisma generate

      - name: Lint
        run: pnpm lint

      - name: Typecheck
        run: pnpm typecheck

      - name: Run unit tests with coverage
        run: pnpm test --coverage

      - name: Run integration tests (pglite)
        run: pnpm test:integration

      - name: Upload coverage report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: coverage-${{ github.run_id }}
          path: coverage/
          retention-days: 14

  build:
    name: Build & push image (${{ matrix.image }})
    needs: [test, changes]
    # Build/push só roda em push pra main/staging E se algum arquivo runtime mudou.
    # workflow_dispatch.inputs.force_deploy = true sobrescreve o filtro pra force-deploy manual.
    if: |
      (github.event_name == 'push' && (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/staging') && needs.changes.outputs.runtime == 'true')
      || (github.event_name == 'workflow_dispatch' && github.event.inputs.force_deploy == 'true')
    runs-on: ubuntu-latest
    permissions:
      contents: read
    strategy:
      fail-fast: false
      matrix:
        include:
          - image: app
            target: runner
          - image: worker
            target: worker-runner

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Resolve environment tag
        id: env
        env:
          REF: ${{ github.ref }}
        run: |
          if [ "$REF" = "refs/heads/main" ]; then
            echo "name=prod" >> "$GITHUB_OUTPUT"
          else
            echo "name=staging" >> "$GITHUB_OUTPUT"
          fi

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3

      - name: Login to private registry
        uses: docker/login-action@v3
        with:
          registry: ${{ secrets.REGISTRY_URL }}
          username: ${{ secrets.REGISTRY_USER }}
          password: ${{ secrets.REGISTRY_PASSWORD }}

      - name: Build & push ${{ matrix.image }}
        uses: docker/build-push-action@v6
        with:
          context: .
          file: ./Dockerfile
          target: ${{ matrix.target }}
          push: true
          provenance: false
          tags: |
            ${{ secrets.REGISTRY_URL }}/demo-app-${{ matrix.image }}:${{ steps.env.outputs.name }}-${{ github.sha }}
            ${{ secrets.REGISTRY_URL }}/demo-app-${{ matrix.image }}:${{ steps.env.outputs.name }}-latest
          cache-from: type=registry,ref=${{ secrets.REGISTRY_URL }}/demo-app-${{ matrix.image }}:buildcache-${{ steps.env.outputs.name }}
          cache-to: type=registry,ref=${{ secrets.REGISTRY_URL }}/demo-app-${{ matrix.image }}:buildcache-${{ steps.env.outputs.name }},mode=max

  auto-merge:
    name: Auto-merge own PRs
    needs: test
    if: github.event_name == 'pull_request' && github.event.pull_request.user.login == github.repository_owner && !github.event.pull_request.draft
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
      actions: read
    steps:
      # Gate cross-workflow: branch protection não disponível no GH Free pra repo privado,
      # então enforcement do quality.yml acontece aqui no auto-merge.
      # Aguarda até quality.yml workflow completar pra esta PR; recusa merge se != success.
      # Usa GITHUB_TOKEN (não PAT) pra ler runs — actions:read scope built-in.
      - name: Wait for Quality Gate workflow
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          REPO: ${{ github.repository }}
          PR_HEAD_SHA: ${{ github.event.pull_request.head.sha }}
        run: |
          # Poll até quality.yml ter conclusão pra este SHA (max 10min).
          for i in $(seq 1 60); do
            CONCLUSION=$(gh run list --workflow quality.yml --commit "$PR_HEAD_SHA" --repo "$REPO" --json conclusion,status --jq '[.[] | select(.status=="completed")][0].conclusion // empty')
            if [ -n "$CONCLUSION" ]; then
              echo "Quality gate conclusion: $CONCLUSION"
              if [ "$CONCLUSION" != "success" ]; then
                echo "::error::Quality gate failed (conclusion=$CONCLUSION) — blocking auto-merge."
                exit 1
              fi
              break
            fi
            echo "Waiting for quality.yml to complete for SHA $PR_HEAD_SHA (attempt $i/60)..."
            sleep 10
          done
          if [ -z "$CONCLUSION" ]; then
            echo "::error::Quality gate did not complete within 10min — blocking auto-merge."
            exit 1
          fi

      - name: Merge PR
        env:
          GH_TOKEN: ${{ secrets.PAT_AUTOMERGE }}
          PR_NUMBER: ${{ github.event.pull_request.number }}
          REPO: ${{ github.repository }}
        run: gh pr merge "$PR_NUMBER" --merge --repo "$REPO"

  deploy-staging:
    name: Deploy to staging
    needs: [test, build, changes]
    runs-on: ubuntu-latest
    if: |
      (github.event_name == 'push' && github.ref == 'refs/heads/staging' && needs.changes.outputs.runtime == 'true')
      || (github.event_name == 'workflow_dispatch' && github.event.inputs.force_deploy == 'true' && github.ref == 'refs/heads/staging')

    steps:
      # Trigger de deploy no Coolify escolhido — shape genérico é webhook HTTP autenticado.
      # exemplo: Coolify expõe um webhook GET por app/serviço, autenticado via Bearer token.
      - name: Trigger Coolify staging app deployment
        env:
          DEPLOY_STAGING_WEBHOOK: ${{ secrets.DEPLOY_STAGING_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_STAGING_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"

      - name: Trigger Coolify staging worker deployment
        env:
          DEPLOY_STAGING_WORKER_WEBHOOK: ${{ secrets.DEPLOY_STAGING_WORKER_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_STAGING_WORKER_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"

  deploy-production:
    name: Deploy to production
    needs: [test, build, changes]
    runs-on: ubuntu-latest
    if: |
      (github.event_name == 'push' && github.ref == 'refs/heads/main' && needs.changes.outputs.runtime == 'true')
      || (github.event_name == 'workflow_dispatch' && github.event.inputs.force_deploy == 'true' && github.ref == 'refs/heads/main')

    steps:
      - name: Trigger Coolify production app deployment
        env:
          DEPLOY_WEBHOOK: ${{ secrets.DEPLOY_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"

      - name: Trigger Coolify production worker deployment
        env:
          DEPLOY_WORKER_WEBHOOK: ${{ secrets.DEPLOY_WORKER_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_WORKER_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"
```

Substituir `demo-app` e `Coolify` na entrevista. `Coolify` genérico assume webhook HTTP GET com Bearer token (shape mais comum); ajustar o `run:` do step conforme a API real do provider escolhido caso não siga esse shape.

## `cleanup-branch.yml` — auto-delete remote branches após merge

```yaml
name: Cleanup merged branches

on:
  pull_request:
    types: [closed]
    branches: [staging, main]

jobs:
  cleanup:
    if: github.event.pull_request.merged == true
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - name: Delete merged feature branch
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          BRANCH: ${{ github.event.pull_request.head.ref }}
          REPO: ${{ github.repository }}
        run: |
          # Lista de PROTEGIDAS, não de prefixos permitidos: o workflow só dispara
          # em PR merged pra tronco, então qualquer head ref aqui é branch de
          # trabalho. Filtrar por prefixo (feature/*, fix/*…) quebra em silêncio
          # quando o gerenciador de worktrees gera nomes com outro padrão
          # (ex.: <git-username>/<tarefa>) — ver § Worktrees.
          case "$BRANCH" in
            main | master | staging | develop)
              echo "Skipped: $BRANCH (protected)"
              ;;
            *)
              gh api "repos/$REPO/git/refs/heads/$BRANCH" --method DELETE
              echo "Deleted: $BRANCH"
              ;;
          esac
```

## Deploy

Deploy via imagem Docker publicada pelo `build` job (ver módulo `ci-test-yml`) e disparada no `Coolify` escolhido — exemplo: Coolify, a partir de webhook + registry Docker.

```dockerfile
# Dockerfile multi-stage sugerido:
# stage 1: deps (pnpm install --frozen-lockfile)
# stage 2: builder (pnpm build)
# stage 3: runner (apenas artefatos de produção)
```

`docker-entrypoint.sh` deve:
1. Aguardar DB estar pronto.
2. Rodar `prisma migrate deploy` (apenas no processo `app`, não no `worker`).
3. Iniciar conforme `RUN_MODE` env var (`app` | `worker`).

```yaml
# docker-compose.yml — serviços:
services:
  postgres:
  redis:          # opcional, se usar workers
  app:            # RUN_MODE=app
  worker:         # RUN_MODE=worker (opcional)
```

## Variáveis ambiente esperadas (Repository secrets)

- `PAT_AUTOMERGE` — PAT com `contents:write` pra trigger de downstream workflows após auto-merge (GITHUB_TOKEN nativo não dispara workflows downstream)
- `REGISTRY_URL`, `REGISTRY_USER`, `REGISTRY_PASSWORD` — credenciais do container registry (GHCR, Docker Hub, registry privado etc — exemplo: Coolify aceita qualquer registry compatível)
- `DEPLOY_WEBHOOK`, `DEPLOY_TOKEN`, `DEPLOY_STAGING_WEBHOOK`, `DEPLOY_STAGING_WORKER_WEBHOOK`, `DEPLOY_WORKER_WEBHOOK` — deploy hooks do `Coolify` escolhido (exemplo: Coolify usa webhook GET + Bearer token, nomeando os secrets como acima)
- `GITHUB_TOKEN` — built-in, usado pelo step Wait-for-Quality (com `actions: read` permission no job)

## CI — scan de dependências e secrets

Complementa o supply-chain mínimo do `pnpm-workspace.yaml` (ver módulo `stack`): aquele bloqueia comportamento arriscado de **install** (lifecycle scripts, subdeps exóticas, pacote recém-publicado); este job de CI audita **vulnerabilidades conhecidas** nas deps já resolvidas e **segredo commitado por engano** — as duas classes de falha que o `pnpm-workspace.yaml` não cobre.

- `pnpm audit --audit-level=high` — falha o job se houver vulnerabilidade `high`/`critical` conhecida em qualquer dependência (direta ou transitiva). Não falha em `low`/`moderate` — ruído demais pra bloquear merge; revisar esses fora do gate.
- exemplo: `gitleaks` — scanner de secret commitado (chave de API, token, private key) no diff da PR. Trocável por qualquer scanner de secret equivalente.
- SAST (static analysis de vulnerabilidade de código, não só de dependência) é opcional — considerar `CodeQL` (nativo GitHub Actions) se o projeto justificar o custo de CI adicional; não é obrigatório pra todo projeto.

### CI workflow — job `security-scan`

Pode viver como job adicional em `test.yml` (ver módulo `ci-test-yml`) ou em workflow próprio `security-scan.yml` — abaixo como workflow independente, mesmo padrão de setup (Node 24 + pnpm) dos outros jobs de CI:

```yaml
name: Security scan

on:
  pull_request:
  push:
    branches: [main, staging]

concurrency:
  group: security-scan-${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

jobs:
  dependency-audit:
    name: pnpm audit (high/critical)
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup pnpm
        uses: pnpm/action-setup@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 24
          cache: pnpm

      - name: Install dependencies
        run: pnpm install --frozen-lockfile

      - name: Audit dependencies
        run: pnpm audit --audit-level=high

  secret-scan:
    name: Secret scan (gitleaks)
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0 # gitleaks precisa do histórico completo pra escanear todos os commits da PR

      # exemplo: gitleaks — trocável por qualquer scanner de secret equivalente
      - name: Run gitleaks
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

- Se algum secret real acabar aparecendo no diff (mesmo em branch descartada): tratar como vazado — revogar/rotacionar a credencial, não só remover do commit. Histórico do git já expôs o valor.
- Falha de `pnpm audit` sem fix disponível upstream: documentar a exceção (issue vinculada) em vez de silenciar o gate — não usar `--audit-level` mais permissivo como workaround permanente.
