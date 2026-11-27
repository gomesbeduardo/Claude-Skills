---
id: observability
title: "Observability (error tracking + logs estruturados)"
group: infra
doc: integrations
travas: Nunca logar payload de auth (senha, token, secret) — mascarar antes do logger
decisoes: Sentry + pino são os exemplos do módulo — outro error tracker/logger estruturado?
toggle: observability
order: 45
placeholders: []
---

## Observability (error tracking + logs estruturados)

**Quando**: projeto vai pra produção e precisa saber o que quebrou sem depender de log grep manual — captura de exceção com contexto (stack, request, usuário) + logs estruturados e correlacionáveis.
**Quando NÃO**: protótipo/MVP local sem tráfego real ainda — adiar até ter algo em produção que vale monitorar.

### Error tracking

- exemplo: Sentry (`@sentry/nextjs`) — trocável por qualquer provedor de error tracking com SDK Next.js equivalente.
- Captura em três camadas: server actions, route handlers e workers — os três pontos onde uma exceção não tratada hoje só aparece em `console.error` (ou nem isso, em produção sem TTY).
- Compõe com `sanitizeError` (ver módulo `error-handling`), não substitui: capturar o erro **real** completo no Sentry (stack, args, contexto) e retornar a versão **sanitizada** ao client. As duas coisas acontecem no mesmo `catch` — uma não impede a outra.

```ts
// dentro do catch de sanitizeError/withSanitize, antes de sanitizar pro client
import * as Sentry from '@sentry/nextjs'

try {
  // ... lógica que pode falhar
} catch (error) {
  Sentry.captureException(error, { extra: { input } })
  throw sanitizeError(error, 'Falha ao processar')
}
```

### Logs estruturados

- exemplo: `pino` — trocável por qualquer logger JSON estruturado equivalente.
- Substituir `console.log`/`console.error` solto por logger com JSON estruturado — texto livre não é buscável/agregável num agregador de logs (Loki, CloudWatch, etc).
- Correlação de request: gerar/propagar um `requestId` (header `x-request-id` ou gerado no proxy/middleware) e incluir em todo log da mesma request — sem isso, debugar uma falha em produção significa grepar por horário aproximado.

```ts
// src/lib/logger.ts
import pino from 'pino'

export const logger = pino({
  level: process.env.NODE_ENV === 'production' ? 'info' : 'debug',
})

// uso: sempre com contexto, nunca string solta
logger.info({ requestId, userId }, 'ação concluída')
logger.error({ requestId, err: error }, 'falha ao processar')
```

- Nunca logar payload de auth (senha, token, secret) mesmo em `debug` — mascarar antes de passar pro logger.
