---
id: security-baseline
title: "Segurança"
group: core
doc: architecture
travas: Secrets só em .env local — nunca commitar; .env.example sem valores reais
toggle: core
order: 19
placeholders: []
---

## Segurança

- `.env.example` é a baseline — apenas chaves documentadas, zero valores reais.
- Secrets só em `.env` local — nunca commitar.
- Schemas de input sempre `.strict()`.
- Erros de auth sempre `"Unauthorized"` genérico.
- Inputs do client sempre validados com Zod antes de qualquer query.
- Rate limiting em rotas mutantes de API.
- Nunca simular sucesso fora de teste: nada de sessão, token, usuário ou resposta de sucesso falsos no código de produção ou atrás de flag de dev. Mock só em arquivo de teste.
- Token secreto que chega pela URL (redefinição de senha, confirmação de e-mail, convite) é lido uma vez e não é copiado para storage, cookie, log, telemetria nem mensagem de erro.
- CSRF: Better Auth já cobre via cookies `SameSite=Lax/Strict` + validação de origin nos próprios endpoints. Server actions são POST same-origin — a combinação já é a baseline; não depender de header customizado (`X-Requested-With` é spoofável em alguns fluxos e redundante com `SameSite`). Só adicionar token CSRF explícito se expor endpoint mutante non-same-origin.
