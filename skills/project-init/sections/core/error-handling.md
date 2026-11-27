---
id: error-handling
title: "Tratamento de erros"
group: core
doc: architecture
toggle: core
order: 13
placeholders: []
---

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

### Contrato de erro HTTP (RFC 9457)

Rota de API que devolve erro responde `application/problem+json` no formato da RFC 9457:

```json
{ "type": "about:blank", "title": "Conflict", "status": 409, "detail": "Já existe um registro com esse identificador", "instance": "/api/<recurso>/<id>", "code": "CONFLICT", "traceId": "<request-id>" }
```

- `code` é o `SafeErrorCode` acima, para o front decidir por código e não por texto.
- `traceId` reaproveita o id da requisição que já vai no log, para cruzar a reclamação do usuário com o log sem expor nada interno.
- Resposta 5xx traz só `title`, `status` e `traceId`, sem `detail` vindo do erro original: nada de stack, SQL, nome de tabela ou mensagem do ORM.
- Erro de validação (400/422) pode trazer a lista de campos inválidos num membro de extensão (`errors: [{ "path": "...", "message": "..." }]`).
- Server action não fala HTTP: continua devolvendo `SafeError`; o formato acima vale para `route.ts` e para quem consome a API de fora.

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
