---
id: mutation-stryker
title: "Stryker mutation testing"
group: ci
doc: ops
toggle: mutation
requires: [ci-test-yml]
order: 64
placeholders: ["<auth-helper>", "<protected-action>", "<access>", "<critical-domain>", "<critical-worker>", "<error-helper>", "<validation-helper>"]
---

## Stryker mutation testing

Mutation testing roda **só** nos critical paths (auth/RBAC/webhooks/cross-cutting helpers e qualquer fluxo que carregue valor de negócio). Codebase Next inteiro = 30-60min; semanal já é caro.

### CI workflow — `mutation.yml` (Stryker semanal)

```yaml
name: Mutation Testing (Stryker)

# Roda semanal (segunda 01h BRT) e via dispatch manual — Stryker em codebase Next demora 30-60min,
# então NÃO rodar em PR. Cadência diária gerava ~2700 min/mês (cap 90min × 30); semanal = ~360 min/mês.
# Mutation score é snapshot de qualidade dos testes; lag de 7 dias é tolerável pra time pequeno.
# Force-run sob demanda via Actions UI → Run workflow (workflow_dispatch).
on:
  schedule:
    # Segunda 04:00 UTC = segunda 01:00 BRT
    - cron: '0 4 * * 1'
  workflow_dispatch:

concurrency:
  group: mutation-${{ github.ref }}
  cancel-in-progress: false

jobs:
  mutation:
    name: Stryker on critical paths
    runs-on: ubuntu-latest
    timeout-minutes: 90

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup pnpm
        uses: pnpm/action-setup@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 24
          cache: pnpm

      - name: Install dependencies
        run: pnpm install --frozen-lockfile

      - name: Generate Prisma client
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/dummy
        run: pnpm prisma generate

      - name: Run Stryker
        run: pnpm test:mutation

      - name: Upload mutation report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: mutation-report-${{ github.run_id }}
          path: reports/mutation/
          retention-days: 30
```

### `stryker.conf.json` template

```jsonc
{
  "$schema": "./node_modules/@stryker-mutator/core/schema/stryker-schema.json",
  "_comment": "Mutation testing config — roda só nos caminhos críticos. Job semanal em CI; NÃO rodar em PR (demora 30-60min em codebase Next completa).",
  "packageManager": "pnpm",
  "plugins": ["@stryker-mutator/vitest-runner"],
  "testRunner": "vitest",
  "vitest": {
    "configFile": "vitest.config.ts",
    "related": false
  },
  "reporters": ["html", "clear-text", "progress"],
  "htmlReporter": {
    "fileName": "reports/mutation/mutation.html"
  },
  "coverageAnalysis": "all",
  "concurrency": 4,
  "timeoutMS": 60000,
  "_incremental_comment": "Incremental armazena resultado anterior em reports/stryker-incremental.json e só re-roda mutantes em código mudado. Runs subsequentes 3-5x mais rápidas. Arquivo é regenerado sob demanda; safe pra gitignore.",
  "incremental": true,
  "incrementalFile": "reports/stryker-incremental.json",
  "_mutate_comment": "Foco em áreas onde testes existem e estão >80% (mutation testing exige base sólida — diretórios <50% retornam lixo). Ajustar paths conforme arquitetura do projeto.",
  "mutate": [
    "src/lib/<auth-helper>.ts",
    "src/lib/<protected-action>.ts",
    "src/lib/<access>.ts",
    "src/app/**/<critical-domain>/actions.ts",
    "src/workers/<critical-worker>.worker.ts",
    "src/app/api/webhooks/**/*.ts",
    "src/lib/<error-helper>.ts",
    "src/lib/<validation-helper>.ts",
    "!src/**/*.test.ts",
    "!src/**/*.spec.ts"
  ],
  "_mutator_comment": "Excluir mutators de baixo sinal: StringLiteral/ObjectLiteral/ArrayDeclaration geram mutantes legítimos mas não detectam bugs reais.",
  "mutator": {
    "excludedMutations": ["StringLiteral", "ObjectLiteral", "ArrayDeclaration"]
  },
  "_ignore_comment": "'!src/generated/**' força o Prisma client gerado (gitignored → Stryker não copiaria por padrão) pro sandbox. Sem isso, todo teste que carrega o client real ou importa @/generated falha no sandbox e o arquivo aparece 0% NoCoverage.",
  "ignorePatterns": [
    "**/node_modules/**",
    "**/dist/**",
    "**/.next/**",
    "**/coverage/**",
    "**/reports/**",
    "!src/generated/**"
  ],
  "_thresholds_comment": "MSI realístico em projetos JS/TS bem testados é 60-80%. Stripe/Google reportam ~70%. Industry 2026: high 80 / low 60 / break 50 é padrão.",
  "thresholds": {
    "high": 80,
    "low": 60,
    "break": 50
  },
  "tempDirName": ".stryker-tmp",
  "cleanTempDir": true,
  "checkers": []
}
```

### Guidance

**Critical-paths-only:** rodar Stryker em tudo é lento e gera ruído em código trivial. Escolher arquivos que (a) já têm cobertura >70% e (b) são vetores de bug com impacto (auth bypass, corrupção de dado crítico / operação de valor, secret leak, webhook trust).

**Incremental + excludedMutations:** `incremental: true` salva resultado anterior em `reports/stryker-incremental.json` (gitignored); runs subsequentes 3-5x mais rápidas. `mutator.excludedMutations` filtra mutators de baixo sinal — geram mutantes legítimos mas raramente refletem bugs reais.

**Thresholds 2026:** `high: 80 / low: 60 / break: 50` é padrão da indústria pra projetos JS/TS bem testados.

**Generate Prisma no workflow:** se `prisma.config.ts` usa `env('DATABASE_URL')` em module-load, o step `pnpm prisma generate` no CI precisa de `DATABASE_URL` dummy no env block. Sem isso falha com `PrismaConfigEnvError`. Ver template `mutation.yml` acima — `DATABASE_URL` dummy no step.
