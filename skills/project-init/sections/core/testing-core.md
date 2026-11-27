---
id: testing-core
title: "Testes"
group: core
doc: testing
travas: Todo actions.ts/route.ts/worker tem teste: auth antes de side effect, RBAC, validação, happy path
toggle: core
order: 18
placeholders: []
---

## Testes

### Escolher a camada certa

**Integration test (pglite + Prisma real)** — default para qualquer coisa que toca o banco. Mockar o ORM testa o mock, não o comportamento — é o antipattern clássico que passa verde com uma query real quebrada. Usar sempre que QUALQUER for verdade:
1. Operação em transação multi-tabela.
2. Query depende de JOIN, `include` aninhado, `groupBy`, agregação.
3. Path exercita constraint (unique, FK, NOT NULL).
4. Atomic claim ou race condition.
5. State machine que muta + lê de volta no mesmo fluxo.

**Unit test (Prisma mockado)** — reservado para lógica **sem** DB: validação (Zod), funções puras, branch/auth-guard onde a chamada ao banco é irrelevante pro que está sendo testado. Rápido, mas não substitui integration quando a query importa.

**E2E (Playwright)** — golden path comercial ponta-a-ponta, RBAC observado pelo usuário.

### Cobertura mínima por arquivo

**`actions.ts`** — cobrir obrigatoriamente:
1. Auth é chamado **antes** de qualquer side effect.
2. Cada `<role>` rejeitado lança erro apropriado.
3. Schema rejeita input inválido e campos extras (`.strict()`).
4. Happy path: args corretos, `revalidatePath` correto, shape de resposta sem `id`.

**`route.ts`** — cobrir: sem sessão → 401; input inválido → 400; RBAC → 403/404; happy path sem `id` exposto.

**Workers** — cobrir: happy path, cancelamento via flag Redis, shutdown graceful, falha de provedor externo.

### Convenções de teste

- Arquivos: `*.test.ts` (nunca `*.spec.ts` — excluído do Vitest por convenção).
- `vi.mock(...)` **antes** de qualquer import do código sob teste (Vitest hoists mocks).
- `beforeEach(() => vi.clearAllMocks())` em toda suite.
- Mocks tipados: `vi.mocked(fn).mockResolvedValue(...)` — não usar `as any` em produção.
- Descrições em PT-BR são aceitas. `it` descreve comportamento, não implementação.
