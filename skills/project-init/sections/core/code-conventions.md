---
id: code-conventions
title: "Convenções de código"
group: core
doc: code-conventions
toggle: core
order: 16
placeholders: []
---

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
