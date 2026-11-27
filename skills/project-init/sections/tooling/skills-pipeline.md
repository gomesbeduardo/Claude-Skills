---
id: skills-pipeline
title: "Skills project-local"
group: tooling
doc: agent-workflow
toggle: agent-tooling
order: 71
placeholders: []
artefatos: <app-name>-tdd, prisma-migration, git-workflow, babysit-pr, cleanup-merged-local
---

## Skills project-local

Skills vivem em `.claude/skills/<nome>/SKILL.md`. Self-contained (descrevem estado atual, sem refs históricas). Agente invoca via tool `Skill` quando contexto bater com `description` da skill.

### Plugins necessários (instalar 1x por máquina, não por projeto)

O pipeline da próxima seção depende de um pacote de skills global — instalação é por máquina/usuário, não parte do setup do projeto:

- **mattpocock/skills** (discovery, spec, tickets, implementação com TDD, review, domínio, pesquisa) — `npx -y skills add mattpocock/skills --skill setup-matt-pocock-skills --agent claude-code` (repo: [github.com/mattpocock/skills](https://github.com/mattpocock/skills)). Depois, **1x por projeto novo**, rodar a skill `setup-matt-pocock-skills` — ela configura issue tracker, vocabulário de triage e layout de domain docs (`docs/agents/`).

Sem ele, o pipeline funciona parcial só com as skills project-local desta seção (review, cleanup) — perde-se discovery estruturado (wayfinder/grill), spec/tickets e a disciplina de implementação.

### Frontmatter obrigatório

```yaml
---
name: <kebab-case>
description: <quando invocar — 1 linha, focada em trigger contextual>
---
```

### Estrutura canônica do body

5 seções (adapt conforme necessário):

1. **`## When to use`** — bullets de contextos onde invocar (≥3 cenários)
2. **`## What it does`** — 1 parágrafo descrevendo output esperado
3. **`## Workflow`** — passos numerados de execução com comandos exatos
4. **`## Anti-patterns`** — listas de coisas a NÃO fazer
5. **`## When stuck`** — fallback se workflow trava

Tamanho típico 80-150 linhas. Mais que isso = candidata a split.

### Pipeline: discovery → spec/tickets → implementação (TDD) → review/babysit → cleanup

Toda tarefa não-trivial passa por essas 5 fases. Cada uma tem uma skill default (mattpocock) e, quando o projeto cria a sua própria (§ seguinte), a do projeto sempre vence a genérica — mesmo gatilho, mas com o flavor do repo.

1. **Discovery / aprofundar** — dois caminhos, pelo tamanho do trabalho: `wayfinder` quando é grande demais pra uma sessão (mapeia em tickets de investigação no tracker, resolvidos um a um); `grill-with-docs` quando o plano cabe numa sessão (entrevista que afia o design e já gera ADR/glossário). Complementares: `grilling` (stress-test rápido, sem doc), `research` (fonte externa não-lib), `domain-modeling` (travar termo/ADR antes de nomear em spec). Bug/comportamento inesperado: `diagnosing-bugs`, sempre.
2. **Spec / tickets** — o fluxo do projeto é o de `docs/agents/spec-first.md`, não a síntese solta da conversa: grilling por modal (a sessão principal pergunta ao responsável, uma decisão por pergunta, com exemplo e recomendação) → spec em `docs/specs/NNN-nome.md` escrita pelo `spec-writer` (Fable) quando fixa regra, dado, arquitetura ou fluxo novo, ou pela sessão principal quando é ajuste pequeno de UI, **sempre com testes de aceite concretos** → revisão básica do `reviewer-sonnet` (modo spec; o `reviewer-opus` se a spec fixa cálculo ou regra de dado delicada) → aprovação do responsável, antes de qualquer código. ADR em `docs/adr/` quando a decisão é difícil de desfazer. Para trabalho grande, `to-tickets` (quebra em tickets tracer-bullet, verticais, com blocking edges) parte da spec aprovada e publica no issue tracker configurado pelo `setup-matt-pocock-skills`; o `to-spec` genérico não substitui esse fluxo.
3. **Implementação (TDD)** — o `worker` (ou `implement`) conduz o slice a partir dos testes de aceite da spec, que entram no brief, e chama a disciplina de TDD (`tdd`): o vermelho observado de cada caso vem antes do código. Quando o projeto criar a sua própria variante (`<project>-tdd`, skill recomendada abaixo), ela substitui a genérica — mesma disciplina red-green-refactor, mas com os mocks, tiers de teste e gates do repo.
4. **Review / babysit** — revisão em dois níveis, por risco: no caminho, o `reviewer-sonnet` (Sonnet, risco comum) ou o `reviewer-opus` (Opus, área sensível, regra de negócio, cálculo e o portão); no fim, a revisão final **uma única vez**, sobre o diff consolidado, antes de abrir o PR: `pr-reviewer` (Fable, recurso escasso) só em alto risco, `reviewer-opus` no resto. `/review-pr` despacha a revisão final junto das lentes especializadas da matriz (§ Review agents). Sem `/review-pr`, a skill `code-review` (genérica) ou o revisor final direto. Monitorar PR até merge: skill project-local de babysit se existir, senão manual ({{#github}}`gh pr checks`, `gh pr view --comments`{{/github}}{{#gitlab}}`glab ci status`, `glab mr view --comments`{{/gitlab}}).
5. **Cleanup** — skill project-local de limpeza mecânica (`cleanup-merged-local`) após merge confirmado.

**Naming — evitar colisão de auto-trigger**: a variante do projeto compete pelo mesmo prompt que a genérica de mesmo gatilho. Nomear especificamente (`<project>-tdd`, nunca `tdd` genérico) — nome igual ao de skill global instalada vira sorte de qual carrega primeiro. Se mesmo assim uma genérica disparar por engano, suprimir via `skillOverrides` (ver módulo Skill overrides).

### Skills project-local que já existem neste repo

O init escreveu estas em `.claude/skills/` — são a camada project-local do pipeline acima, não sugestão a implementar:

- **`<app-name>-tdd`** — disciplina red-green-refactor com os tiers, mocks e cobertura mínima por tipo de arquivo deste projeto. Substitui a `tdd` genérica (ver naming acima).
- **`prisma-migration`** — gera a migration, regenera o client no path configurado, valida que aplica limpa de zero. Respeita as travas de migration imutável e reset com confirmação.
- **`git-workflow`** — branching, commits, worktrees e recuperação de commit na branch errada.
- **`babysit-pr`** — monitora PR pós-criação: poll de CI, resolve conversas de review, e detecta melhoria de baseline pra abrir o PR de ratchet.
- **`cleanup-merged-local`** — remove worktree e branch local cujo PR já mergeou.

Editar é esperado; apagar uma e deixar esta lista falando dela, não — doc que promete artefato inexistente é o defeito que este formato existe pra evitar.

### Skills que o projeto escreve depois (não vêm do init)

Estas dependem de conhecimento que só existe depois das primeiras features, então o init **não** as entrega — descreve o padrão:

- **`check-<regra-crítica>`** — audita violação de uma trava específica por varredura (`grep`/AST) e reporta os arquivos problemáticos. É **uma skill por trava**, não uma genérica: o nome nomeia a regra (ex.: uma pra identificador interno vazando na superfície, outra pra schema sem `.strict()`). Escrever quando uma trava já foi violada duas vezes — antes disso, não se sabe qual varredura pega o caso real.
- **Domain-specific** (rate-limit, segurança de CSV, integração de observability…) — conforme o projeto evolui.

### Invocação

Via Skill tool com nome literal:

```
Skill(skill="git-workflow")
```

Skills de plugins usam namespace prefixado (`<plugin>:<skill>`); as instaladas via `skills add` (mattpocock) e as project-local usam o nome direto.
