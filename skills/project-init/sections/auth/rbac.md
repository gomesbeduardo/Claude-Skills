---
id: rbac
title: "RBAC"
group: auth
doc: architecture
travas: Mutação é default-deny — sem roles: explícito, só <ROLE_A> passa | Role resolvido do banco a cada checagem — nunca do token/da sessão do client
decisoes: Quantos tiers de role o produto tem e o que cada tier enxerga? O módulo assume dois (<ROLE_A>/<ROLE_B>) — mais tiers = modelar o enum e a hierarquia de leitura agora
toggle: rbac
requires: [auth]
order: 36
placeholders: ["<ROLE_A>", "<ROLE_B>", "<entity>"]
---

## RBAC

O role do usuário mora **no banco**, não no token — não pode ser forjado.

**Default de mutação = default-deny.** `protectedAction` aplica um role restrito (`roles: ['<ROLE_A>']`) automaticamente quando não há `roles:` explícito — esquecer de configurar é seguro.

Para liberar a outros tiers, `roles:` explícito:
```ts
scope: { entity: '<entity>', cuid: (i) => i.entityCuid, roles: ['<ROLE_A>', '<ROLE_B>'] }
```

O conjunto de roles e a hierarquia de acesso (quem vê o quê) são específicos de cada projeto — modelar como enum no schema, resolver sempre a partir do banco a cada checagem, nunca aceitar role vindo do token/sessão do client.
