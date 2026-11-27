---
id: helpers-auth
title: "Auth helpers"
group: auth
doc: architecture
travas: Auth falha sempre com "Unauthorized" genérico — nunca vazar se usuário existe, sessão expirou ou faltou permissão
toggle: auth
order: 31
placeholders: ["<ROLE_A>"]
---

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
