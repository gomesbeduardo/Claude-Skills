---
id: db-core
title: "Banco de dados"
group: core
doc: architecture
travas: Nunca expor id INT em URL/response/client state — cuid na superfície, INT interno | Nunca editar migration existente — sempre migration nova | Nunca rodar prisma migrate reset sem confirmação explícita
toggle: core
order: 12
placeholders: []
---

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
