---
id: caching
title: "Cache (Next.js 16)"
group: core
doc: architecture
toggle: core
order: 22
placeholders: ["<entity>"]
---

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
