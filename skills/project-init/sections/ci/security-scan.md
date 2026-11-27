---
id: security-scan
title: "CI — scan de dependências e secrets"
group: ci
doc: ops
toggle: ci-cd
order: 68
placeholders: []
---

## CI — scan de dependências e secrets

Complementa o supply-chain mínimo do `pnpm-workspace.yaml` (ver módulo `stack`): aquele bloqueia comportamento arriscado de **install** (lifecycle scripts, subdeps exóticas, pacote recém-publicado); este job de CI audita **vulnerabilidades conhecidas** nas deps já resolvidas e **segredo commitado por engano** — as duas classes de falha que o `pnpm-workspace.yaml` não cobre.

- `pnpm audit --audit-level=high` — falha o job se houver vulnerabilidade `high`/`critical` conhecida em qualquer dependência (direta ou transitiva). Não falha em `low`/`moderate` — ruído demais pra bloquear merge; revisar esses fora do gate.
- exemplo: `gitleaks` — scanner de secret commitado (chave de API, token, private key) no diff da PR. Trocável por qualquer scanner de secret equivalente.
- SAST (static analysis de vulnerabilidade de código, não só de dependência) é opcional — considerar `CodeQL` (nativo GitHub Actions) se o projeto justificar o custo de CI adicional; não é obrigatório pra todo projeto.

### CI workflow — job `security-scan`

Pode viver como job adicional em `test.yml` (ver módulo `ci-test-yml`) ou em workflow próprio `security-scan.yml` — abaixo como workflow independente, mesmo padrão de setup (Node 24 + pnpm) dos outros jobs de CI:

```yaml
name: Security scan

on:
  pull_request:
  push:
    branches: [main, staging]

concurrency:
  group: security-scan-${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

jobs:
  dependency-audit:
    name: pnpm audit (high/critical)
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

      - name: Audit dependencies
        run: pnpm audit --audit-level=high

  secret-scan:
    name: Secret scan (gitleaks)
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0 # gitleaks precisa do histórico completo pra escanear todos os commits da PR

      # exemplo: gitleaks — trocável por qualquer scanner de secret equivalente
      - name: Run gitleaks
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

- Se algum secret real acabar aparecendo no diff (mesmo em branch descartada): tratar como vazado — revogar/rotacionar a credencial, não só remover do commit. Histórico do git já expôs o valor.
- Falha de `pnpm audit` sem fix disponível upstream: documentar a exceção (issue vinculada) em vez de silenciar o gate — não usar `--audit-level` mais permissivo como workaround permanente.
