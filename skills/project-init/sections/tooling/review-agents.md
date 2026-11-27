---
id: review-agents
title: "Review agents + comando /review-pr"
group: tooling
doc: agent-workflow
toggle: agent-tooling
order: 72
placeholders: []
artefatos: quality-reviewer, security-reviewer, test-coverage-reviewer, rbac-reviewer, review-pr
decisoes: A matriz path→lente cobre os paths reais deste projeto, ou tem linha faltando/sobrando? | Os limites do quality-reviewer (600 linhas por arquivo, 80 por função) valem aqui?
---

## Review agents + comando /review-pr

### Quem revisa o quê

Fable é o recurso mais escasso e só aparece em três papéis, só em alto risco (advisor, `spec-writer`, `pr-reviewer`); o resto da revisão é Sonnet e Opus, divididos por risco.

- **Revisor do caminho, por risco** (os dois são agentes globais, com a mesma postura de QA e dev sênior implacável: começam do "bloqueado", rodam os testes, tentam quebrar, conferem a spec e os testes de aceite item a item). **`reviewer-sonnet` (Sonnet, effort medium)** cobre o risco comum: revisão básica de spec (modo spec), docs, fatia de `worker` comum e a nova revisão de rodada de correção pequena. **`reviewer-opus` (Opus, effort high)** cobre o alto risco do caminho: código de área sensível (inclusive o que a sessão principal escreveu), regra de negócio, cálculo ou contagem de dado, o portão de PR e a conferência de números. Rodada de correção que só mexe em texto a sessão principal confere por `grep`. Fatia trivial (texto, estilo, teste que só acrescenta caso) ela confere pelo diff. Um revisor por frente, nunca dois na mesma coisa. Quem implementa não revisa o próprio trabalho.
- **Revisão final do PR, uma única vez**, sobre o diff consolidado, antes de abrir, pelo risco: **alto risco** (área sensível, regra de negócio, cálculo ou dado, portão de PR) é do **`pr-reviewer`** (agente global, Fable); **risco comum** (UI comum, docs, processo, refatoração sem mudança de regra) é do **`reviewer-opus`**, com o selo `revisado-por-opus`. Na dúvida, é alto risco; nunca os dois no mesmo PR. PR só de doc comum dispensa. Quando ele aprova (ou aprova com ajustes e todos fecham no loop), a sessão principal põe o selo (rótulo) `revisado-por-fable`; com outro veredito, o selo não é posto.
- Os dois moram em `~/.claude/agents/` (global); o projeto não os copia.
- **As lentes especializadas** (`quality-reviewer`, `security-reviewer`, `test-coverage-reviewer`, `rbac-reviewer`, abaixo) são chamadas **só quando o diff toca a área delas** — ver a matriz. Elas somam à revisão final, não a substituem.
- **Veredito no PR**: o veredito da revisão final vai para a seção `## Revisão` do corpo do PR, na linha `- PR reviewer (Fable): **<veredito>**` (`(Opus)` quando a revisão final foi do `reviewer-opus`) com UM valor em negrito (`aprovado`, `aprovado com ajustes`, `bloqueado` ou `dispensado`); o hook global `pr-revisao.sh` nega {{#github}}`gh pr create`{{/github}}{{#gitlab}}`glab mr create`{{/gitlab}} sem ele. `dispensado` só vale para PR só de doc comum.
- **Conferência de números**: só quando a mudança mexe em cálculo, contagem ou classificação de dado — o `reviewer-opus` (revisor de cálculo e dado) monta à mão o resultado esperado de alguns casos (inclusive de borda) com os dados sintéticos de teste e compara com o código. Fora disso não se pede.
- **Revisão visual é da sessão principal**: nenhum revisor vê a tela. Em mudança de UI, abrir o dev server, tirar o screenshot e conferir contra a prancha aprovada e o design system **antes** do code review.
- **Selos por revisor** (rótulos postos pela sessão principal logo depois de abrir o PR): `revisado-por-fable` (veredito do `pr-reviewer` aprovado, ou aprovado com ajustes com todo achado crítico, alto e médio fechado no loop; baixo não bloqueia), `revisado-por-opus` e `revisado-por-sonnet` (revisões do `reviewer-opus` ou do `reviewer-sonnet`, nas fatias e nas rodadas de correção, fechadas sem achado crítico, alto ou médio aberto; `revisado-por-opus` é também o selo da revisão final de risco comum) e `revisado-por-codex` (só quando o revisor adversário estiver ligado). Selo diz quem revisou; **não libera merge**.
- **Revisão humana**: PR importante só faz merge com o rótulo `revisado-por-humano`, posto pelo responsável depois do último commit; nenhum selo o substitui (ver `docs/agents/agent-workflow.md § Revisão humana`).

**Estes artefatos já existem no repo** — o init os escreveu em `.claude/agents/` e `.claude/commands/`, não são sugestão a implementar:

| Artefato | Arquivo | Lente |
|---|---|---|
| `quality-reviewer` | `.claude/agents/quality-reviewer.md` | tamanho, duplicação, camada, nome |
| `security-reviewer` | `.claude/agents/security-reviewer.md` | secret, validação, bypass, isolamento |
| `test-coverage-reviewer` | `.claude/agents/test-coverage-reviewer.md` | lacuna de cenário, mock demais, teste tautológico |
| `rbac-reviewer` | `.claude/agents/rbac-reviewer.md` | quem pode fazer o quê (só com RBAC ativo) |
| `/review-pr` | `.claude/commands/review-pr.md` | despacha a revisão final pelo risco (`pr-reviewer` ou `reviewer-opus`) mais as lentes da matriz, em paralelo, e consolida |

Os quatro agents do projeto rodam em **Opus com effort high** (`model: opus`, `effort: high`) e são **só leitura** (`disallowedTools: [Edit, Write, NotebookEdit]`): revisam, nunca corrigem. A postura é a dos revisores globais — culpado até provar o contrário, tom duro permitido, todo achado com prova (`path:linha` e o cenário que quebra).

Editar é esperado — eles são o default validado, não escritura. O que **não** dá é apagar um e deixar esta seção falando dele: doc que promete artefato inexistente é o defeito que este formato existe pra evitar.

Agents project-local vivem em `.claude/agents/<nome>.md`. Frontmatter `name` + `description`, body = **system prompt** do subagent. Tamanho típico 60-140 linhas.

### Gravidade e loop de correção

Os quatro níveis valem para todos os revisores (globais e lentes), em português:

| Gravidade | O que é |
|---|---|
| **crítico** | quebra comportamento, perde ou exclui dado, falha de segurança, trava do projeto quebrada, critério da spec não entregue |
| **alto** | bug provável em caso de borda, teste de aceite faltando, erro engolido, regressão, desenho que trava o próximo passo |
| **médio** | dívida de desenho, teste fraco, nome que engana, caso raro sem tratamento |
| **baixo** | acabamento, estilo que o projeto documenta |

**Trava do projeto quebrada é sempre crítico.** O revisor não rebaixa gravidade para facilitar e a sessão principal repassa o achado como veio.

**Crítico, alto e médio entram no loop de correção automática**; baixo vira recomendação no corpo do PR. Antes de corrigir, a sessão principal confere no código se o achado é real (achado errado volta ao responsável com a prova, nunca é descartado em silêncio). O loop:

1. anota o SHA atual (`BASE`);
2. quem implementou (o `worker` em área segura, a sessão principal em área sensível) corrige **a lista inteira**, com **um teste por achado** (falha antes, passa depois) e a **suíte inteira** rodando de novo;
3. o revisor do caminho daquela área (`reviewer-sonnet` ou `reviewer-opus`, pelo risco) revisa **só `BASE..HEAD`** (rodada que só mexe em texto, a sessão principal confere por `grep`);
4. repete, no máximo **3 voltas**. Para e leva ao responsável quando o mesmo achado volta, a correção exige decisão de regra de negócio, as voltas acabam, ou há discordância com prova dos dois lados.

### Formato de saída dos revisores

`reviewer-sonnet`, `reviewer-opus`, `pr-reviewer` e as lentes respondem no mesmo formato, **em inglês e curto** (a sessão principal traduz para o responsável e para o PR):

```
## Review — <scope>
**Verdict:** blocked | approved with fixes | approved
### Summary
- What changed: <1-3 lines>
- Where: <files / areas>
- Why: <request or spec item it serves>
### Spec compliance
✅ compliant | ❌ issues found | ⚠️ cannot verify from diff — <item>
### Findings
| # | Severity | Axis (Standards/Spec) | File:line | Problem | Proof (command/input → output) | Expected fix |
### Recommendations (advisory, do not block)
### Verified / Suspected / Not reviewed
### Commands run
```

Verdict: **blocked** com qualquer crítico ou alto aberto; **approved with fixes** só com médio ou baixo; **approved** sem achado médio ou acima. Verificado (leu ou rodou) fica separado de suspeita (não confirmou), e suspeita não vira crítico. O eixo **Standards** é travas, convenções e design system do projeto; **Spec** é a spec aprovada e o PRD, item a item. Sem achado, a tabela fica vazia: resultado válido.

### Frontmatter

```yaml
---
name: <reviewer-name>
description: <quando dispatchar — 1 linha contextual>
model: opus
effort: high
disallowedTools: [Edit, Write, NotebookEdit]
---
```

### Body — system prompt do subagent

Estrutura canônica:

1. **Persona e postura** — qual lente o agent aplica (ex: "Você revisa diffs procurando violações de RBAC") e a postura: culpado até provar o contrário, tom duro permitido, todo achado com prova
2. **Escopo** — quais arquivos/padrões focar; o que IGNORAR
3. **Procedimento** — como ler o diff ({{#github}}`gh pr diff <N>`{{/github}}{{#gitlab}}`glab mr diff <N>`{{/gitlab}}), o que verificar
4. **Output format obrigatório** — o formato da seção anterior (§ Formato de saída dos revisores), com o eixo sempre **Standards** e `Spec compliance` marcada ⚠️ (a spec é do `pr-reviewer`)

Output padronizado permite dedupe por `File:line` quando o orquestrador roda múltiplos em paralelo.

### O que cada um checa

Detalhe completo no corpo de cada agent — aqui só o suficiente pra saber quem chamar:

- **`rbac-reviewer`** — mudança em wrapper de auth, resolvedor de escopo, função de leitura. Garante default-deny e papel resolvido do banco. Flag: `try/catch` engolindo a checagem, mutação sem wrapper, escopo derivado de input do cliente.
- **`quality-reviewer`** — tamanho de arquivo (>600 linhas) e de função (>80), duplicação ≥10 linhas, violação de camada, nome descrevendo implementação. Flag: serviço importando de `next/*`, `eslint-disable` sem justificativa.
- **`security-reviewer`** — secret no código, validação de input, bypass de auth, vazamento entre escopos, mass assignment, OWASP 2025. Flag: `process.env` fora do módulo validado, schema sem `.strict()`, identificador interno exposto.
- **`test-coverage-reviewer`** — lacuna de cenário de risco, sinal de mutação, comportamento vs implementação. Flag: `actions.ts` sem teste de auth-antes-do-efeito, teste tautológico, mock do banco onde havia constraint.

Cada um lê as **travas** do `CLAUDE.md` antes de começar — invariante do projeto é sempre crítico, e fica num lugar só em vez de duplicada nos quatro.

### Pre-PR review matrix

`/review-pr` é **manual** — não roda em CI. Custa tokens. A revisão final (`pr-reviewer` em alto risco, `reviewer-opus` no resto) roda sempre que há código no diff (uma vez, antes de abrir o PR); a matriz decide só as **lentes extras**, conforme arquivos tocados (mesma OR-inclusive logic do skip-deploy filter).

Inspecionar o diff antes da decisão:

```bash
git diff --name-only staging..HEAD
```

| Arquivos tocados | Lentes a rodar (além da revisão final) |
|---|---|
| `src/**/actions.ts`, `src/**/route.ts`, auth/RBAC helpers, `src/app/api/webhooks/**` | TODOS 4 |
| `src/services/**`, `src/workers/**`, `src/lib/**` (não-auth), `src/schemas/**` | security + quality + test-coverage |
| UI components, pages, `loading.tsx` | quality + test-coverage |
| `prisma/schema.prisma`, `prisma/migrations/**` | security + test-coverage |
| `*.test.ts`, `__tests__/**` (sem source change) | test-coverage só |
| {{#github}}`.github/workflows/**`{{/github}}{{#gitlab}}`.gitlab-ci.yml`, `.gitlab/**`{{/gitlab}}, `Dockerfile` | security + quality |
| `package.json`, lockfile | security (supply chain) |
| docs, CI configs, skills, tooling configs (`eslint.config.*`, `.prettierrc.*`, `.jscpd.json`, `stryker.conf.json`, `vitest.config.*`, `quality-baseline.json`) | nenhuma lente (só a revisão final, ou `dispensado` se for só doc comum) |

Mix de paths → união dos requeridos.

Endereçar **crítico, alto e médio no loop, antes de abrir o PR** (baixo vai como recomendação no body). Auto-merge mergeia assim que `test` passa — review só vale se rodar pré-PR.

### Command `/review-pr`

Mora em `.claude/commands/review-pr.md` (já escrito) e roda o roteiro inteiro do fim da tarefa, do diff ao link do PR. O que ele faz:

1. Resolve a forja, a base e o diff (número de PR, branch, ou branch atual vs base); diff só de doc comum dispensa a revisão final.
2. Confere as pré-condições: portões verdes, spec com testes de aceite existindo, revisão visual feita, achados do caminho resolvidos.
3. Lê **esta matriz** para decidir quais lentes rodar (a tabela acima é a fonte de verdade; o comando não a duplica) e despacha a revisão final pelo risco (`pr-reviewer` em alto risco, `reviewer-opus` no resto) e as lentes em paralelo, numa mensagem só, com brief completo **em inglês** (pasta, diff, eixos Padrões e Spec, portões, foco).
4. Dedupe achado sobreposto (mesmo `File:line` e descrição equivalente → uma linha) e ordena por gravidade; roda o **loop de correção** (crítico, alto e médio; máximo 3 voltas; baixo vira recomendação).
5. Monta o corpo no padrão (oito seções, com o resumo da revisão e a tabela de achados na `## Revisão`), sobe a branch e abre o PR.
6. Põe os selos por revisor (`revisado-por-fable`, `revisado-por-opus`, `revisado-por-sonnet`; `revisado-por-codex` só com o revisor adversário ligado) e comenta no PR a lista de **Mudanças na forja** (uma linha por mudança, com o link; {{#github}}`gh pr comment <n> --body-file <arquivo>`{{/github}}{{#gitlab}}`glab mr note <n> -m "$(cat <arquivo>)"`{{/gitlab}}) e entrega o link com o resumo e a mesma lista.
7. Pergunta antes de postar qualquer comentário no PR.

**Revisor adversário de outro fornecedor (previsto, desligado):** o encaixe está reservado no comando para um revisor de outro fornecedor (por exemplo o Codex CLI) que reveria o mesmo diff no mesmo formato de saída e daria o selo `revisado-por-codex`. Fica desligado até o responsável decidir; nada roda sozinho.

A decisão final (merge / bloquear / discutir) é do humano lendo o output: o comando não mergeia e nunca põe o rótulo `revisado-por-humano`{{#gitlab}} nem aprova o MR{{/gitlab}}.
