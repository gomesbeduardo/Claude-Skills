---
id: protected-action
title: "Padrão de server action"
group: auth
doc: architecture
travas: Server action sempre via protectedAction() — handler recebe contexto já autorizado, sem gate manual
toggle: auth
requires: [helpers-auth]
order: 32
placeholders: ["<entity>", "<ROLE_A>"]
---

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
