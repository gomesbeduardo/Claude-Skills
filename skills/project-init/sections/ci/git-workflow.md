---
id: git-workflow
title: "Git workflow"
group: ci
doc: git-workflow
travas: Nunca commitar nem dar push direto em staging ou main — todo trabalho entra por PR a partir de branch própria | Commit termina com o trailer Co-Authored-By: Claude <noreply@anthropic.com>; nunca Claude-Session:, link de sessão nem "Generated with Claude Code" | Corpo de PR segue .github/pull_request_template.md e termina com "Desenvolvido com apoio do Claude Code."
toggle: ci-cd
order: 60
placeholders: []
---

## Git workflow

```
feature/<nome>  →  PR → staging  →  merge  →  draft PR staging → main  →  merge
                       ↓                          ↓
                  CI obrigatório            CI obrigatório
                  + review opcional         + 1 review obrigatório
                       ↓                          ↓
                 staging env                  produção
```

**Regras**:
- Nunca commitar nem dar push direto em `staging` ou `main`: o trabalho vai numa branch própria (livre para push) e entra na `staging` por **PR**; a `main` só recebe PR vindo da `staging`.
- **Feature branch sempre a partir de `staging`** (não de `main`).
- Toda tarefa que toca código roda em **worktree dedicada**, criada pelo gerenciador de worktrees do ambiente — ver § seguinte.
- PR `feature → staging` para testar no ambiente real. Auto-merge quando CI verde.
- PR `staging → main` mantido como **draft** acumulando features validadas em staging. Promove pra ready quando o lote está pronto pra produção.
- CI bloqueia merge se falhar (lint + typecheck + unit tests).
- **Quality gate** (workflow `quality.yml` independente) compara baseline vs PR; enforcement via branch protection (GH Pro/Enterprise) ou via cross-workflow poll no auto-merge job (GH Free workaround, se o módulo quality-gate estiver ativo, ver § Quality gate). Sem enforcement, gate é informativo.

**Pré-PR local**: `pnpm check && pnpm typecheck && pnpm test`. Quando paths tocados requerem, rodar review agents conforme matrix (se o módulo review-agents / agent-tooling estiver ativo, ver § Review agents).

**Commits**: Conventional Commits — `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`. Atômicos, sem refactor não-relacionado misturado.

**Atribuição**: o commit termina com o trailer padrão do Git, e só ele:

```
Co-Authored-By: Claude <noreply@anthropic.com>
```

Nunca `Claude-Session:`, link de sessão nem "🤖 Generated with Claude Code", em commit, corpo de PR ou comentário. Vale também para o brief de `worker` (diga exatamente qual trailer usar).

**Padrão de PR**: escrito para quem não acompanhou o trabalho, sem jargão interno, cada código citado (spec 003, ADR 0002, #71) com uma cláusula dizendo o que é. Título em Conventional Commits. O corpo segue `.github/pull_request_template.md`, com estas oito seções, nesta ordem:

1. `## Contexto` — o problema e por que agora; links para a spec, o ADR e a issue.
2. `## O que mudou` — cada comportamento ou arquivo numa linha, com o antes e o depois em linguagem simples.
3. `## Como testar` — passos reproduzíveis por outra pessoa (comandos, dados de teste, tela e clique).
4. `## Evidências` — saída dos testes (o vermelho antes do verde de cada fatia), lint/typecheck/build, screenshot antes e depois quando muda tela.
5. `## Riscos e rollback` — o que pode quebrar (dados, compatibilidade, outras telas) e como reverter.
6. `## Fora do escopo` — o que ficou de fora de propósito.
7. `## Revisão` — a linha `- PR reviewer (Fable): **<veredito>**` (`(Opus)` quando a revisão final foi do `reviewer-opus`, em PR de risco comum) com UM valor em negrito (aprovado, aprovado com ajustes, bloqueado ou dispensado), o resumo (o que mudou, onde, por quê), a **tabela de achados** (gravidade crítico/alto/médio/baixo, eixo Padrões ou Spec, `arquivo:linha`, problema e o que foi feito), as recomendações (os baixos), o loop de correção (quantas voltas) e a revisão humana (rótulo `revisado-por-humano`, só do responsável, para PR importante). Os selos por revisor (`revisado-por-fable`, `revisado-por-opus`, `revisado-por-sonnet`, `revisado-por-codex`) são postos pela sessão principal depois de abrir e **não liberam merge**.
8. `## Checklist` — spec conferida item a item, testes novos, portões verdes, design system, docs atualizadas.

Depois de abrir e pôr os selos, a sessão principal **comenta no PR** a lista de mudanças na forja (branch, PR aberto, fechado ou com a base trocada, rótulo criado ou posto, proteção, variável; uma linha cada, com o link) com {{#github}}`gh pr comment N --body-file F`{{/github}}{{#gitlab}}`glab mr note N -m "$(cat F)"`{{/gitlab}}, e repete a lista no relatório ao responsável. Não vai no corpo, porque os selos entram depois dele.

O corpo **termina** com a linha "Desenvolvido com apoio do Claude Code." (sem emoji, sem link). Com o toggle `agent-tooling`, o hook global `pr-revisao.sh` nega a abertura do PR sem as seções Contexto, O que mudou, Como testar, Riscos e Revisão ou sem o veredito, e nega o merge de PR importante sem o rótulo `revisado-por-humano` (ver `docs/agents/agent-workflow.md`).
