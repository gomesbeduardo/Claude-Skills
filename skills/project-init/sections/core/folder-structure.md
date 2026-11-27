---
id: folder-structure
title: "Estrutura de pastas"
group: core
doc: structure
toggle: core
order: 11
placeholders: []
---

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
