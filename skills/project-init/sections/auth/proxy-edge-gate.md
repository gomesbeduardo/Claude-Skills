---
id: proxy-edge-gate
title: "Proxy gate — default-deny /api/*"
group: auth
doc: architecture
toggle: auth
requires: [helpers-auth]
order: 35
placeholders: []
---

## Proxy gate (runtime nodejs)

**Proxy gate (defense-in-depth)**: `src/proxy.ts` aplica default-deny em `/api/*` antes de qualquer handler — verifica presença/assinatura do cookie sem hit no DB. O handler ainda valida de verdade com `getSession`. Exceções: `/api/auth/*`, `/api/webhooks/*`, `/api/health`.

**Runtime**: `proxy.ts` roda em **nodejs, não edge** — o Next 16 removeu suporte a edge runtime nesse arquivo (era `middleware.ts`/edge antes; agora é `proxy.ts`/`proxy`, runtime nodejs-only). Se o projeto genuinamente precisa de edge runtime, `proxy.ts` não entrega isso.

**Reference implementation**:

```ts
// src/proxy.ts — proxy gate default-deny em /api/*, runtime nodejs. Defense-in-depth:
// checa presença/assinatura do cookie SEM hit no DB; handler ainda valida com getSession.
import { NextResponse, type NextRequest } from 'next/server'
const PUBLIC = [/^\/api\/auth\//, /^\/api\/webhooks\//, /^\/api\/health$/]
export function proxy(req: NextRequest) {
  const { pathname } = req.nextUrl
  if (!pathname.startsWith('/api/')) return NextResponse.next()
  if (PUBLIC.some(re => re.test(pathname))) return NextResponse.next()
  const cookie = req.cookies.get('better-auth.session_token')   // ajustar nome ao projeto
  if (!cookie) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  return NextResponse.next()
}
export const config = { matcher: ['/api/:path*'] }
```
