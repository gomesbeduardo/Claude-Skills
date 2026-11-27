---
id: validation
title: "Validação Zod"
group: core
doc: architecture
travas: Input schemas sempre com .strict() | Nunca redeclarar enum em Zod — z.enum(PrismaEnum) do client gerado | z.cuid().parse() antes de qualquer query com CUID do cliente
toggle: core
order: 14
placeholders: []
---

## Validação Zod

- Schemas em `src/schemas/` (um arquivo por domínio).
- Enums Prisma são source of truth. Usar `z.enum(PrismaEnumName)` importando do client gerado. **Nunca** redeclarar valores `z.enum(['<VALUE_A>', ...])` — drift garantido.
- Input schemas sempre com `.strict()` — bloqueia mass assignment.
- `z.cuid().parse(input)` antes de qualquer query que receba CUID do cliente.
