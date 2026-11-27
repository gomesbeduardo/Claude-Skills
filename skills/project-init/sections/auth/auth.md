---
id: auth
title: "Autenticação"
group: auth
doc: architecture
decisoes: Método de login — default do módulo: Google OAuth + email/senha com verificação. O produto precisa de outro (OTP por email, magic link, mais providers)? B2B com scanner corporativo de link consome magic link antes do usuário — preferir OTP nesse caso
toggle: auth
order: 30
placeholders: []
---

## Autenticação

Better Auth com adapter Prisma. Endpoints em `src/app/api/auth/[...all]/route.ts`. Config em `src/lib/auth.ts`.

- Google OAuth + email/senha com verificação obrigatória (`requireEmailVerification: true`).
- `advanced.database.generateId: 'serial'` — tabelas de auth usam INT id (coerente com o dual-ID).

Checagem de sessão e regra de erro invariante: ver § Auth helpers (módulo helpers-auth).

Proxy gate (defense-in-depth em `/api/*`, runtime nodejs): ver § Proxy gate — default-deny /api/* (módulo proxy-edge-gate).

**Layout NUNCA é a checagem autoritativa.** No App Router, layout e page renderizam de forma **concorrente** — a query da page executa mesmo que o layout fosse redirecionar. Em soft-navigation, o client pode pedir só o segmento que mudou: uma requisição RSC forjada (header `Next-Router-State-Tree` apontando direto pro leaf) faz o servidor renderizar **só a page, sem executar o layout pai**. `requireRole`/`redirect()` em `layout.tsx` é defesa-em-profundidade + composição de UI (esconder tabs/links) — a checagem que sempre roda vive na função que toca o dado.
