---
id: redis-bullmq
title: "Redis + BullMQ"
group: infra
doc: architecture
decisoes: Quais filas/workers o produto precisa de cara? Nomear as primeiras já orienta a estrutura de src/workers
toggle: redis-bullmq
order: 40
placeholders: []
---

## Redis + BullMQ

**Quando**: jobs assíncronos, filas com retry, pub/sub para UI em tempo real.  
**Quando NÃO**: CRUD simples sem background processing.
- Workers rodam como **processo separado** (`pnpm dev:workers`), nunca dentro do Next.js.
- Se filas/jobs "não acontece nada" em dev, os workers não estão rodando.
- Job options default: `attempts: 3`, backoff exponencial a partir de 5s.

### Workers e service layer

- Workers consomem os mesmos serviços que server actions — mantém comportamento idêntico.
- Workers são orquestradores finos; regra de negócio fica no serviço.

### Testes

**Workers** — cobrir: happy path, cancelamento via flag Redis, shutdown graceful, falha de provedor externo.
