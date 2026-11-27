---
id: env-validation
title: "Validação de env em boot"
group: core
doc: architecture
travas: Nunca ler process.env direto — sempre importar env de src/env.ts
toggle: core
order: 21
placeholders: []
---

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
