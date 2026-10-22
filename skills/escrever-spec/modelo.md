# Modelo de spec (para projeto sem modelo próprio)

Use só quando o projeto não tem modelo (`docs/specs/README.md` ou o que o `CLAUDE.md` disser).
As seções marcadas "se couber" entram pelo nível da spec (micro, padrão, abrangente) e somem
quando não reduzem incerteza.

```markdown
# NNN — Título curto

**Status:** rascunho | aprovada (dd/mm, escolha) | feita (PR/MR)
**Pedido:** a frase do responsável, literal.
**Decisões ligadas:** Dxx ou ADR (o que diz, numa cláusula).

## Problema
O que está errado ou faltando hoje, com exemplo concreto; quem é afetado e o resultado esperado.

## Contexto atual (se couber)
Comportamento de hoje e restrições, com a fonte (arquivo, decisão).

## Regras e fluxos (se couber)
Condições, estados e transições, validações, permissões.

## Critérios de aceite
- C1 — Dado …, quando …, então … (como será verificado: teste, captura, comando)

## Testes de aceite
| # | Critério | Dado (entrada exata) | Ação | Resultado esperado (exato) | Tipo e arquivo |
|---|---|---|---|---|---|
| T1 | C1 | … | … | … | unidade, `…test.ts` |
Inclua borda (vazio, limite, dado antigo), erro e pelo menos um caso rejeitado. Conta passo a
passo quando calcula.

## Contratos e restrições técnicas (se couber)
Formato, API, persistência, compatibilidade, segurança, desempenho medível. Marque o que é
decisão existente (com a fonte) e o que é recomendação.

## Fora do escopo
- …

## Suposições (se couber)
- S1 — … (por que é seguro supor; onde aparece)

## Perguntas abertas
- P1 — … (exemplo concreto; impacto; recomendação)
```
