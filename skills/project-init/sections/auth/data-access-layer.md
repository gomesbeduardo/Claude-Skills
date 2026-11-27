---
id: data-access-layer
title: "Padrão de leitura server-side (Data Access Layer)"
group: auth
doc: architecture
travas: Função de leitura resolve identidade e autorização dentro de si — nunca confia no caller
toggle: auth
requires: [helpers-auth]
order: 33
placeholders: ["<Entity>", "<role>", "<ROLE_A>"]
---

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
