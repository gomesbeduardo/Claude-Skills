---
id: integration-pglite
title: "Integration test (pglite)"
group: testing
doc: testing
toggle: integration
order: 50
placeholders: []
---

## Integration test (pglite)

**Integration test (pglite + Prisma real)** — quando QUALQUER for verdade:
1. Operação em transação multi-tabela.
2. Query depende de JOIN, `include` aninhado, `groupBy`, agregação.
3. Path exercita constraint (unique, FK, NOT NULL).
4. Atomic claim ou race condition.
5. State machine que muta + lê de volta no mesmo fluxo.

### Convenção

- Arquivos ficam em `__tests__/integration/` — pglite-backed, multi-tabela.
- Rodar via `pnpm test:integration`, separado da suite unit (`pnpm test`).
