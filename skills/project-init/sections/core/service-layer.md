---
id: service-layer
title: "Service layer"
group: core
doc: architecture
travas: src/services/* com zero deps de Next.js — workers consomem os mesmos serviços
toggle: core
order: 15
placeholders: []
---

## Service layer

`src/services/*` = lógica de negócio pura:
- Zero deps de Next.js (`headers()`, `cookies()`, `revalidatePath()` são proibidos aqui).
- Workers consomem os mesmos serviços que server actions — mantém comportamento idêntico.
- Workers são orquestradores finos; regra de negócio fica no serviço.
