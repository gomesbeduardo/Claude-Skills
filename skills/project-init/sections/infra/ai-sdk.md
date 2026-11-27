---
id: ai-sdk
title: "AI (Vercel AI SDK)"
group: infra
doc: integrations
decisoes: Quais providers do AI SDK o produto realmente usa (openai/google/xai)? Instalar e documentar só os usados
toggle: ai
order: 44
placeholders: []
---

## AI (Vercel AI SDK)

**Quando**: transcrição, embeddings, geração de texto.  
- Usar `ai` + `@ai-sdk/openai` (adicionar `@ai-sdk/google`, `@ai-sdk/xai` conforme necessário).
- exemplo: Vercel AI SDK + OpenAI — trocável (adicionar `@ai-sdk/google`, `@ai-sdk/xai` conforme necessário).
