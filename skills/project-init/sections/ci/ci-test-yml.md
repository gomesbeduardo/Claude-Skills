---
id: ci-test-yml
title: "CI test.yml (test + build + deploy + auto-merge)"
group: ci
doc: ops
toggle: ci-cd
requires: [deploy]
order: 62
placeholders: ["<app-name>", "<deploy-provider>"]
---

## `test.yml` — test + build + deploy + auto-merge com Quality Gate enforcement

```yaml
name: Test

# NOTA: o gate de qualidade vive em .github/workflows/quality.yml (independente).
# Enforcement acontece via auto-merge job abaixo (step "Wait for Quality Gate workflow"):
# poll de gh run list até quality.yml completar; bloqueia merge se conclusion != success.
# Workaround pra GH Free (sem branch protection em repo privado).

on:
  pull_request:
  push:
    branches: [main, staging]
  workflow_dispatch:
    inputs:
      force_deploy:
        description: 'Force build + deploy mesmo sem mudanças em runtime files'
        type: boolean
        default: false

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: true

jobs:
  changes:
    name: Detect runtime changes
    runs-on: ubuntu-latest
    permissions:
      pull-requests: read
      contents: read
    outputs:
      runtime: ${{ steps.filter.outputs.runtime }}
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      # Filter detecta se a PR ou o push tocou em arquivo runtime-relevante.
      # OR-inclusivo: deploya se QUALQUER path do filtro mudou.
      # Default: se nada da lista mudou, pula build + deploy (docs, CI, skills, scripts, tests).
      - name: Filter changed paths
        id: filter
        uses: dorny/paths-filter@v3
        with:
          filters: |
            runtime:
              - 'src/**'
              - 'prisma/schema.prisma'
              - 'prisma/migrations/**'
              - 'prisma/seed*.ts'
              - 'prisma.config.ts'
              - 'package.json'
              - 'pnpm-lock.yaml'
              - 'public/**'
              - 'next.config.*'
              - 'tsconfig.json'
              - 'tsconfig.*.json'
              - 'Dockerfile'
              - 'docker-entrypoint*'
              - 'tailwind.config.*'
              - 'postcss.config.*'

  test:
    name: Lint, typecheck, unit tests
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

      - name: Lint
        run: pnpm lint

      - name: Typecheck
        run: pnpm typecheck

      - name: Run unit tests with coverage
        run: pnpm test --coverage

      - name: Run integration tests (pglite)
        run: pnpm test:integration

      - name: Upload coverage report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: coverage-${{ github.run_id }}
          path: coverage/
          retention-days: 14

  build:
    name: Build & push image (${{ matrix.image }})
    needs: [test, changes]
    # Build/push só roda em push pra main/staging E se algum arquivo runtime mudou.
    # workflow_dispatch.inputs.force_deploy = true sobrescreve o filtro pra force-deploy manual.
    if: |
      (github.event_name == 'push' && (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/staging') && needs.changes.outputs.runtime == 'true')
      || (github.event_name == 'workflow_dispatch' && github.event.inputs.force_deploy == 'true')
    runs-on: ubuntu-latest
    permissions:
      contents: read
    strategy:
      fail-fast: false
      matrix:
        include:
          - image: app
            target: runner
          - image: worker
            target: worker-runner

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Resolve environment tag
        id: env
        env:
          REF: ${{ github.ref }}
        run: |
          if [ "$REF" = "refs/heads/main" ]; then
            echo "name=prod" >> "$GITHUB_OUTPUT"
          else
            echo "name=staging" >> "$GITHUB_OUTPUT"
          fi

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3

      - name: Login to private registry
        uses: docker/login-action@v3
        with:
          registry: ${{ secrets.REGISTRY_URL }}
          username: ${{ secrets.REGISTRY_USER }}
          password: ${{ secrets.REGISTRY_PASSWORD }}

      - name: Build & push ${{ matrix.image }}
        uses: docker/build-push-action@v6
        with:
          context: .
          file: ./Dockerfile
          target: ${{ matrix.target }}
          push: true
          provenance: false
          tags: |
            ${{ secrets.REGISTRY_URL }}/<app-name>-${{ matrix.image }}:${{ steps.env.outputs.name }}-${{ github.sha }}
            ${{ secrets.REGISTRY_URL }}/<app-name>-${{ matrix.image }}:${{ steps.env.outputs.name }}-latest
          cache-from: type=registry,ref=${{ secrets.REGISTRY_URL }}/<app-name>-${{ matrix.image }}:buildcache-${{ steps.env.outputs.name }}
          cache-to: type=registry,ref=${{ secrets.REGISTRY_URL }}/<app-name>-${{ matrix.image }}:buildcache-${{ steps.env.outputs.name }},mode=max

  auto-merge:
    name: Auto-merge own PRs
    needs: test
    if: github.event_name == 'pull_request' && github.event.pull_request.user.login == github.repository_owner && !github.event.pull_request.draft
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
      actions: read
    steps:
      # Gate cross-workflow: branch protection não disponível no GH Free pra repo privado,
      # então enforcement do quality.yml acontece aqui no auto-merge.
      # Aguarda até quality.yml workflow completar pra esta PR; recusa merge se != success.
      # Usa GITHUB_TOKEN (não PAT) pra ler runs — actions:read scope built-in.
      - name: Wait for Quality Gate workflow
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          REPO: ${{ github.repository }}
          PR_HEAD_SHA: ${{ github.event.pull_request.head.sha }}
        run: |
          # Poll até quality.yml ter conclusão pra este SHA (max 10min).
          for i in $(seq 1 60); do
            CONCLUSION=$(gh run list --workflow quality.yml --commit "$PR_HEAD_SHA" --repo "$REPO" --json conclusion,status --jq '[.[] | select(.status=="completed")][0].conclusion // empty')
            if [ -n "$CONCLUSION" ]; then
              echo "Quality gate conclusion: $CONCLUSION"
              if [ "$CONCLUSION" != "success" ]; then
                echo "::error::Quality gate failed (conclusion=$CONCLUSION) — blocking auto-merge."
                exit 1
              fi
              break
            fi
            echo "Waiting for quality.yml to complete for SHA $PR_HEAD_SHA (attempt $i/60)..."
            sleep 10
          done
          if [ -z "$CONCLUSION" ]; then
            echo "::error::Quality gate did not complete within 10min — blocking auto-merge."
            exit 1
          fi

      - name: Merge PR
        env:
          GH_TOKEN: ${{ secrets.PAT_AUTOMERGE }}
          PR_NUMBER: ${{ github.event.pull_request.number }}
          REPO: ${{ github.repository }}
        run: gh pr merge "$PR_NUMBER" --merge --repo "$REPO"

  deploy-staging:
    name: Deploy to staging
    needs: [test, build, changes]
    runs-on: ubuntu-latest
    if: |
      (github.event_name == 'push' && github.ref == 'refs/heads/staging' && needs.changes.outputs.runtime == 'true')
      || (github.event_name == 'workflow_dispatch' && github.event.inputs.force_deploy == 'true' && github.ref == 'refs/heads/staging')

    steps:
      # Trigger de deploy no <deploy-provider> escolhido — shape genérico é webhook HTTP autenticado.
      # exemplo: Coolify expõe um webhook GET por app/serviço, autenticado via Bearer token.
      - name: Trigger <deploy-provider> staging app deployment
        env:
          DEPLOY_STAGING_WEBHOOK: ${{ secrets.DEPLOY_STAGING_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_STAGING_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"

      - name: Trigger <deploy-provider> staging worker deployment
        env:
          DEPLOY_STAGING_WORKER_WEBHOOK: ${{ secrets.DEPLOY_STAGING_WORKER_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_STAGING_WORKER_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"

  deploy-production:
    name: Deploy to production
    needs: [test, build, changes]
    runs-on: ubuntu-latest
    if: |
      (github.event_name == 'push' && github.ref == 'refs/heads/main' && needs.changes.outputs.runtime == 'true')
      || (github.event_name == 'workflow_dispatch' && github.event.inputs.force_deploy == 'true' && github.ref == 'refs/heads/main')

    steps:
      - name: Trigger <deploy-provider> production app deployment
        env:
          DEPLOY_WEBHOOK: ${{ secrets.DEPLOY_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"

      - name: Trigger <deploy-provider> production worker deployment
        env:
          DEPLOY_WORKER_WEBHOOK: ${{ secrets.DEPLOY_WORKER_WEBHOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        run: |
          curl --fail --request GET \
            "$DEPLOY_WORKER_WEBHOOK" \
            --header "Authorization: Bearer $DEPLOY_TOKEN"
```

Substituir `<app-name>` e `<deploy-provider>` na entrevista. `<deploy-provider>` genérico assume webhook HTTP GET com Bearer token (shape mais comum); ajustar o `run:` do step conforme a API real do provider escolhido caso não siga esse shape.
