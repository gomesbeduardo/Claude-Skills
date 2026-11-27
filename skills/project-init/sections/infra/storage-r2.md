---
id: storage-r2
title: "Cloudflare R2 (ou S3-compatible)"
group: infra
doc: integrations
decisoes: R2 é o default — outro S3-compatible (AWS S3, MinIO)? Muda envs e endpoint, não o padrão de presigned upload
toggle: storage
order: 41
placeholders: []
---

## Cloudflare R2 (ou S3-compatible)

**Quando**: uploads, exportações, assets gerados.  
**Quando NÃO**: projeto sem armazenamento de arquivo.
- Usar `@aws-sdk/client-s3` (R2 é S3-compatible).
- exemplo: Cloudflare R2 — trocável por qualquer storage S3-compatible (S3, MinIO, etc.).
