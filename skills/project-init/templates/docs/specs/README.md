# Specs

Toda mudança de comportamento ou de tela começa aqui, antes do código (SDD, spec antes do código), e os testes saem dos critérios (TDD). Fluxo:

1. **Spec** `NNN-nome.md` com o modelo abaixo, status "rascunho". Quem escreve: o subagente `spec-writer` (Fable, recurso escasso) **só** quando a spec fixa regra de negócio, cálculo ou modelo de dados; a sessão principal em todo o resto (fluxo de tela, UI, usabilidade, processo), depois de grilling por modal (uma decisão por pergunta, com exemplo e recomendação).
2. **Revisão básica** do `reviewer-sonnet` (Sonnet, modo spec; `reviewer-opus` se a spec fixa cálculo ou regra de dado delicada): critério ambíguo, borda faltando, teste de aceite sem dado concreto, conta errada, contradição com ADR ou spec existente, regra presumida.
3. **Prancha** quando a mudança for visual (artifact ou protótipo descartável com as opções e capturas reais).
4. **Aprovação** do responsável, que é a final: status vira "aprovada", com a data e o que ele escolheu.
5. **Testes** escritos a partir dos testes de aceite da spec, vistos falhando (vermelho).
6. **Código** até os testes passarem (verde); nada além do que a spec pede.
7. **Code review**: o revisor do caminho revisa a fatia contra a spec, item a item (`reviewer-opus` se toca área sensível, regra de negócio ou cálculo; `reviewer-sonnet` no resto) (conferência de números só quando a mudança mexe em cálculo, contagem ou classificação). Achado **crítico, alto ou médio** entra no loop de correção (quem implementou corrige a lista inteira, um teste por achado, suíte inteira de novo; o revisor do caminho revisa só o trecho corrigido, e rodada só de texto a sessão principal confere por `grep`; no máximo 3 voltas); baixo vira recomendação. No fim, a revisão final do diff consolidado, uma única vez e nos eixos Padrões e Spec: `pr-reviewer` (Fable) só em alto risco (área sensível, regra de negócio, cálculo ou dado, portão de PR), `reviewer-opus` no resto.
8. **PR** pelo modelo `.github/pull_request_template.md`, conferindo cada critério com a prova Depois de aberto, a sessão principal põe os selos de quem revisou (`revisado-por-fable`, `revisado-por-opus`, `revisado-por-sonnet`) e comenta no PR a lista de mudanças na forja (uma linha cada, com o link; {{#github}}`gh pr comment N --body-file F`{{/github}}{{#gitlab}}`glab mr note N -m "$(cat F)"`{{/gitlab}}); selo informa e não libera merge. PR importante só faz merge com o rótulo `revisado-por-humano`, posto pelo responsável.

Spec que muda no caminho volta para "rascunho" e é reaprovada, nunca alterada em silêncio. Dispensa: correção trivial (texto, typo, lint) e protótipo descartável para prancha, que nunca vai para a branch principal.

Regra de negócio não se presume: o que a spec não consegue fixar vira pergunta aberta, com exemplo concreto e a recomendação, e o critério fica marcado como pendente dela.

## Modelo

```markdown
# NNN — Título curto

**Status:** rascunho | aprovada (dd/mm, escolha) | feita (PR #)
**Pedido:** a frase do responsável, literal.
**Decisões ligadas:** ADR ou spec relacionado (o que diz, numa cláusula).

## Problema
O que está errado ou faltando hoje, com exemplo concreto.

## Critérios de aceite
- Dado …, quando …, então … (como será verificado: teste, captura, comando)

## Testes de aceite
Casos concretos por critério; o worker transforma cada um em teste que falha antes do código.
| # | Critério | Dado (entrada exata) | Ação | Resultado esperado (exato) | Tipo e arquivo |
|---|---|---|---|---|---|
| T1 | C1 | … (valores, não "um registro qualquer") | … | … | unidade, `src/…test.ts` |
Inclua os casos de borda (vazio, duplicado, limite, dado antigo) e pelo menos um que deve ser rejeitado. Quando a regra conta ou calcula, mostre a conta esperada.

## Fora do escopo
- …

## Perguntas abertas
- … (com a recomendação)
```
