---
id: new-project-setup
title: "Setup de um novo projeto"
group: core
doc: setup
toggle: core
order: 20
placeholders: []
---

## Setup de um novo projeto

```bash
# 1. Criar
pnpm create next-app@latest my-project --typescript --tailwind --eslint --app --src-dir

# 2. Adicionar deps core
pnpm add prisma better-auth zod
pnpm add -D vitest @vitest/coverage-v8 @vitest/ui tsx

# 3. Configurar tsconfig.json
# "paths": { "@/*": ["./src/*"] }
# "strict": true

# 4. Configurar prisma/schema.prisma (ver seção DB acima)

# 5. Docker para dev
# docker-compose.yml com postgres (+ redis se usar workers)

# 6. Dois terminais em dev
# Terminal 1: pnpm dev
# Terminal 2: pnpm dev:workers    (se usar BullMQ)
```

### Infra local com dado

- Inicialização (senha, identidade de cluster, `.env` da infra) roda uma vez. Depois, só subir, parar e checar; nunca gerar senha ou identidade nova por cima de dado já inicializado.
- Volume e dado local só são removidos (`docker compose down -v`, reset de banco) com pedido explícito do responsável.
- A checagem de saúde fala o protocolo do serviço (o banco responde a uma consulta, o Redis responde `PONG`); porta aberta não prova que o serviço funciona.
- Rotina de infraestrutura não usa cache de build.

### Variáveis de ambiente mínimas

```env
# Sempre
DATABASE_URL=postgresql://user:pass@localhost:5432/mydb
NEXT_PUBLIC_APP_URL=http://localhost:3000
BETTER_AUTH_SECRET=<random-32-chars>
BETTER_AUTH_URL=http://localhost:3000
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

# Redis/BullMQ — opcional, só se usar workers (comentado por padrão)
# REDIS_URL=redis://localhost:6379

# Storage — opcional, só se usar R2/S3 (comentado por padrão)
# R2_ENDPOINT=
# R2_ACCESS_KEY_ID=
# R2_SECRET_ACCESS_KEY=
# R2_BUCKET_NAME=

# AI — opcional, só se usar (comentado por padrão)
# OPENAI_API_KEY=
```

### Checklist pré-primeiro-commit

- [ ] `.env.example` sem valores reais
- [ ] `.env` no `.gitignore`
- [ ] `pnpm-lock.yaml` **fora** do `.gitignore` (deve ser commitado)
- [ ] **`.gitignore` versiona o contrato de agente** — `.claude/agents/`, `.claude/commands/`, `.claude/skills/` `.claude/settings.json`, `.claude/time-de-agentes.json` (trava de quem coda o quê) e `.claude/pr-review.json` (listas do hook de PR) commitados; só worktrees e `settings.local.json` ignorados. Ignorar `.claude/` inteiro torna os review agents invisíveis em qualquer clone novo, e a doc que os descreve volta a ser órfã:

  ```gitignore
  # `.claude/*` e não `.claude/` — com a barra o git não desce no diretório
  # e as negações abaixo não valeriam
  .claude/*
  !.claude/agents/
  !.claude/commands/
  !.claude/skills/
  !.claude/settings.json
  !.claude/time-de-agentes.json
  !.claude/pr-review.json
  ```
- [ ] Prisma com `schemas = ["public"]` explícito
- [ ] Client Prisma gerado em `src/generated/` (não em `node_modules`)
- [ ] `tsconfig.json` com `"@/*": ["./src/*"]`
- [ ] `vitest.config.ts` com alias `@/` → `src/`
- [ ] `proxy.ts` (runtime nodejs) com default-deny em `/api/*`
- [ ] `loading.tsx` para toda rota que faz fetch
- [ ] `pnpm-workspace.yaml` com `ignoreScripts: true`, `minimumReleaseAge: 10080`, `blockExoticSubdeps: true` (pnpm ≥10.26)
- [ ] versões no `package.json` sem `^` ou `~` (exatas); usar `pnpm install --frozen-lockfile` em CI
