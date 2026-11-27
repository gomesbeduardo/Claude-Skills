---
id: env-secrets
title: "Variáveis de ambiente esperadas (Repository secrets)"
group: ci
doc: ops
toggle: ci-cd
order: 67
placeholders: ["<deploy-provider>"]
---

## Variáveis ambiente esperadas (Repository secrets)

- `PAT_AUTOMERGE` — PAT com `contents:write` pra trigger de downstream workflows após auto-merge (GITHUB_TOKEN nativo não dispara workflows downstream)
- `REGISTRY_URL`, `REGISTRY_USER`, `REGISTRY_PASSWORD` — credenciais do container registry (GHCR, Docker Hub, registry privado etc — exemplo: Coolify aceita qualquer registry compatível)
- `DEPLOY_WEBHOOK`, `DEPLOY_TOKEN`, `DEPLOY_STAGING_WEBHOOK`, `DEPLOY_STAGING_WORKER_WEBHOOK`, `DEPLOY_WORKER_WEBHOOK` — deploy hooks do `<deploy-provider>` escolhido (exemplo: Coolify usa webhook GET + Bearer token, nomeando os secrets como acima)
- `GITHUB_TOKEN` — built-in, usado pelo step Wait-for-Quality (com `actions: read` permission no job)
