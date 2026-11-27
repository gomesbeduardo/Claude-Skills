---
id: stack
title: "Stack + supply chain"
group: core
doc: stack
travas: Nunca usar npm ou yarn — sempre pnpm
toggle: core
order: 10
placeholders: []
---

## Stack

| Camada | Lib | Versão |
|---|---|---|
| Runtime | Node + pnpm | 24 / 10 |
| Framework | Next.js App Router + React | 16 / 19 |
| Estilo | Tailwind | 4 |
| DB | PostgreSQL + Prisma | 17 / 7 |
| Auth | Better Auth | 1.4 |
| Validação | Zod | 4 |
| Testes | Vitest + coverage v8 | 4 |

**Nunca usar npm ou yarn** — sempre pnpm. Lockfile é `pnpm-lock.yaml`.

**Supply chain mínimo** (`pnpm-workspace.yaml`, pnpm ≥10.26 — ideal ≥11):

```yaml
publicHoistPattern:
  - typescript

ignoreScripts: true

minimumReleaseAge: 10080 # 7 dias, em minutos (7 * 24 * 60)

blockExoticSubdeps: true
```

- `ignoreScripts: true` — bloqueia lifecycle hooks (`preinstall`, `postinstall`, etc.) do **próprio** projeto; vetor direto dos ataques de supply chain (ex: TanStack/mai-2025). A partir do pnpm v10, scripts de lifecycle de **dependências de terceiros** já são bloqueados por padrão via `allowBuilds`/`onlyBuiltDependencies` — esta chave é reforço adicional, independente disso.
- `minimumReleaseAge: 10080` — rejeita versões publicadas há menos de 7 dias (valor em **minutos**, não dias); captura a maioria dos pacotes maliciosos antes do takedown.
- `blockExoticSubdeps: true` — restringe dependências **transitivas** a fontes confiáveis (registries configurados, paths locais, links de workspace). Não bloqueia dependências **diretas** via git — isso exige revisão manual do `package.json`.

Versão mínima do pnpm: **10.26** (para ter as 4 chaves disponíveis). A partir do **pnpm v11**, `.npmrc` passa a servir só para auth/registry — todo o resto (incluindo estas 4 chaves) deve estar em `pnpm-workspace.yaml`, em camelCase.

Versões no `package.json` **sem `^` ou `~`** + `pnpm install --frozen-lockfile` = pin total via lockfile. Trade-off: `ignoreScripts` quebra pacotes com build nativo (ex: `@napi-rs/*`, `node-gyp`); instalar esses com `--ignore-scripts=false` quando necessário.
