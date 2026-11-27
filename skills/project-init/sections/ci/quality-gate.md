---
id: quality-gate
title: "Quality gate"
group: ci
doc: ops
travas: Nunca regredir quality-baseline.json — ratchet só desce
toggle: quality
requires: [ci-test-yml]
order: 63
placeholders: []
---

## Quality gate

CI compara cada PR contra `quality-baseline.json` versionado. Falha se métrica regrediu. Ratchet manual quando melhora — baseline só desce.

### Métricas trackadas

`quality-baseline.json` (root do repo, checked in):

```json
{
  "generatedAt": "2026-01-01T00:00:00.000Z",
  "metrics": {
    "eslint": {
      "warnings": 0,
      "errors": 0,
      "complexityViolations": 0,
      "maxLinesViolations": 0,
      "maxLinesPerFunctionViolations": 0
    },
    "duplication": {
      "percentage": 0.0,
      "duplicatedLines": 0,
      "totalLines": 0
    }
  }
}
```

Valores reais populados no bootstrap inicial.

### Thresholds (industry default 2026)

ESLint rules em `eslint.config.mjs`, scoped a `src/`:

```js
{
  files: ['src/**/*.{ts,tsx}'],
  rules: {
    complexity: ['warn', 10],
    'max-lines': ['warn', { max: 300, skipBlankLines: true, skipComments: true }],
    'max-lines-per-function': ['warn', { max: 50, skipBlankLines: true, skipComments: true }],
  },
},
```

`warn` (não `error`) — legacy absorvido via baseline; ratchet força redução, hard error não.

jscpd config `.jscpd.json`:

```json
{
  "threshold": 1,
  "minTokens": 50,
  "absolute": true,
  "gitignore": true,
  "ignore": [
    "**/*.test.ts",
    "**/*.spec.ts",
    "src/generated/**",
    "dist/**",
    ".next/**",
    "coverage/**",
    "node_modules/**",
    "prisma/migrations/**",
    "src/components/ui/**"
  ],
  "reporters": ["json", "console"],
  "format": ["typescript", "javascript", "tsx", "jsx"],
  "output": "./report"
}
```

### Script `scripts/quality-gate.ts` (shape)

Modos: `measure | compare | baseline`. tsx + `execFileSync` (sem shell, args como array — sem command injection).

Estrutura mínima:

```ts
import { execFileSync, type SpawnSyncReturns } from 'node:child_process'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'

type Metrics = {
  generatedAt: string
  metrics: {
    eslint: {
      warnings: number; errors: number;
      complexityViolations: number;
      maxLinesViolations: number;
      maxLinesPerFunctionViolations: number;
    }
    duplication: {
      percentage: number;
      duplicatedLines: number;
      totalLines: number;
    }
  }
}

// Roda ESLint com --format=json; captura JSON mesmo se exit 1 (errors).
function runEslint() {
  let raw: string
  try {
    raw = execFileSync('pnpm', ['exec', 'eslint', '.', '--format=json'], {
      encoding: 'utf8', maxBuffer: 50 * 1024 * 1024,
    })
  } catch (err) {
    const e = err as SpawnSyncReturns<string>
    if (typeof e.stdout === 'string' && e.stdout.length > 0) raw = e.stdout
    else throw err
  }
  return parseEslint(raw)
}

// Roda jscpd com path; captura JSON do reportPath mesmo se exit 1 (threshold breach).
function runJscpd() {
  try { execFileSync('pnpm', ['exec', 'jscpd', 'src/'], { stdio: 'pipe' }) }
  catch { /* report ainda escrito */ }
  return parseJscpd(readFileSync('./report/jscpd-report.json', 'utf8'))
}

// Compare: emite annotations GitHub Actions
// ::error title=QUALITY_REGRESSED::metric=X baseline=Y current=Z delta=+N  → exit 1
// ::notice title=QUALITY_IMPROVED::metric=X baseline=Y current=Z delta=-N  → exit 0
```

Exportar `parseEslint` e `parseJscpd` pra unit tests. Usar guard `invokedDirectly` (sufixo de `process.argv[1]`) pro CLI dispatch não disparar quando o módulo for importado por testes.

`package.json` scripts:

```json
"quality:measure": "tsx scripts/quality-gate.ts measure",
"quality:compare": "tsx scripts/quality-gate.ts compare",
"quality:baseline": "tsx scripts/quality-gate.ts baseline"
```

`.gitignore`: `quality-metrics-current.json`, `.jscpd/`, `report/`.

### Bootstrap

```bash
pnpm add -D jscpd
pnpm quality:measure
pnpm quality:baseline
git add quality-baseline.json .jscpd.json scripts/quality-gate.ts package.json .gitignore
git commit -m "chore(quality): bootstrap quality gate"
```

### Enforcement

Idealmente: branch protection com `Quality gate` como required status check (GH Pro/Enterprise).

**GH Free private repo:** branch protection indisponível. Workaround — auto-merge job no `test.yml` faz poll cross-workflow do `quality.yml` via `gh run list --workflow quality.yml --commit $PR_HEAD_SHA` e bloqueia merge se conclusion != success. Ver template do `test.yml` no módulo de CI (job `auto-merge` step "Wait for Quality Gate workflow").

### CI workflow — `quality.yml` (independente)

```yaml
name: Quality Gate

on:
  pull_request:
  push:
    branches: [main, staging]

concurrency:
  group: quality-${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

jobs:
  quality:
    name: Quality gate (baseline + jscpd)
    runs-on: ubuntu-latest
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

      - name: Measure quality metrics
        run: pnpm quality:measure

      - name: Compare against baseline
        run: pnpm quality:compare

      - name: Upload current metrics
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: quality-metrics-${{ github.run_id }}
          path: quality-metrics-current.json
          retention-days: 14
```
