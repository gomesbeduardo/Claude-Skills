---
id: skill-overrides
title: "skillOverrides — versionado, não local"
group: tooling
doc: agent-workflow
toggle: skill-overrides
requires: [skills-pipeline]
order: 75
placeholders: []
---

## skillOverrides — versionado, não local

Quando uma skill de projeto substitui uma global (ver § Naming, módulo Skills project-local), silenciar a global em `.claude/settings.json` (**não** `.local.json`) — é regra de correção do projeto, não preferência pessoal; precisa sobreviver a um clone novo. `.claude/*` costuma estar no `.gitignore` — liberar esse arquivo explicitamente:

```
.claude/*
!.claude/agents
!.claude/commands
!.claude/skills
!.claude/settings.json
```

```json
{
  "skillOverrides": {
    "tdd": "user-invocable-only",
    "diagnosing-bugs": "user-invocable-only"
  }
}
```

`user-invocable-only` não desinstala a skill — só impede auto-trigger; continua acessível chamando por nome. `settings.local.json` (gitignored, pessoal) fica só pra permissões/preferência individual.
