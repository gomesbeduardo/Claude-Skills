---
id: api-route-pattern
title: "Padrão de API route"
group: auth
doc: architecture
toggle: auth
requires: [auth]
order: 34
placeholders: []
---

## Padrão de API route

```ts
export async function GET(req: Request, { params }: { params: { cuid: string } }) {
  const session = await auth.api.getSession({ headers: req.headers })
  if (!session) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  
  const cuid = z.cuid().parse(params.cuid)   // validar antes de qualquer query
  const data = await prisma.foo.findUnique({ where: { cuid }, select: { cuid: true, ... } })
  if (!data) return NextResponse.json({ error: 'Not found' }, { status: 404 })
  
  return NextResponse.json(data)  // nunca incluir id INT
}
```
