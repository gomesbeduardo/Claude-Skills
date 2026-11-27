---
id: deploy
title: "Deploy (Docker)"
group: ci
doc: ops
decisoes: Default: imagem Docker multi-stage + webhook no provedor. Serverless/PaaS sem Docker muda o módulo inteiro — qual o modelo real de deploy?
toggle: ci-cd
order: 66
placeholders: ["<deploy-provider>"]
---

## Deploy

Deploy via imagem Docker publicada pelo `build` job (ver módulo `ci-test-yml`) e disparada no `<deploy-provider>` escolhido — exemplo: Coolify, a partir de webhook + registry Docker.

```dockerfile
# Dockerfile multi-stage sugerido:
# stage 1: deps (pnpm install --frozen-lockfile)
# stage 2: builder (pnpm build)
# stage 3: runner (apenas artefatos de produção)
```

`docker-entrypoint.sh` deve:
1. Aguardar DB estar pronto.
2. Rodar `prisma migrate deploy` (apenas no processo `app`, não no `worker`).
3. Iniciar conforme `RUN_MODE` env var (`app` | `worker`).

```yaml
# docker-compose.yml — serviços:
services:
  postgres:
  redis:          # opcional, se usar workers
  app:            # RUN_MODE=app
  worker:         # RUN_MODE=worker (opcional)
```
