---
name: <app-name>-tdd
description: Disciplina red-green-refactor deste projeto — tiers de teste, padrões de mock, cobertura mínima por tipo de arquivo. Use ao construir feature ou corrigir bug test-first, ou quando pedirem TDD.
---

# <app-name>-tdd

Flavor deste projeto da disciplina de TDD. Substitui a skill genérica `tdd` — mesma disciplina red-green-refactor, mas com os tiers, mocks e gates deste repo. Os detalhes canônicos moram em `docs/agents/testing.md`; divergência entre as duas, a doc ganha.

## When to use

- Construindo feature nova (action, rota, worker, serviço).
- Corrigindo bug — o teste que reproduz vem antes do fix.
- Pediram "red-green-refactor", "test-first", ou TDD explicitamente.
- Não sabe em qual tier o teste vai (unit / integração / e2e).

## O laço

- **Red antes de green.** Escreva o teste que falha primeiro, depois só o código suficiente pra passar. Não antecipe teste futuro nem feature especulativa.
- **Uma fatia por volta.** Um seam, um teste, uma implementação mínima. Fatia vertical, nunca "todos os testes primeiro, depois toda a implementação" — teste em lote verifica comportamento *imaginado*.
- **Refactor não faz parte do laço.** Ele é etapa de review, depois do verde.

## Seams — onde o teste vive

Um **seam** é a fronteira pública onde você observa comportamento sem alcançar o interior. Teste vive em seam, nunca contra interno.

**Só testar em seam pré-acordado.** Antes de escrever teste, escreva quais seams estão sob teste e confirme com o humano. Nenhum teste em seam não confirmado. Quando a feature veio de uma spec, os seams já foram acordados lá — reuse, não redecida.

## Tiers deste projeto

{{TODO:tiers}}

> Preencher no init (Ato 5): quais tiers este projeto tem, o que vai em cada um e o comando
> de cada suite. O que não existir, não citar — tier fantasma faz o agente escrever teste
> que não roda.

Regra de decisão, independente dos tiers existentes: a query exercita constraint, JOIN, `groupBy`, transação ou claim atômico? Então **não mocke o banco** — é teste de integração. Lógica pura, sem I/O? Unit.

## Cobertura mínima por tipo de arquivo

| Arquivo | Obrigatório | Por risco |
|---|---|---|
| `actions.ts` | auth checada **antes** do efeito colateral; happy path | rejeição por papel; schema rejeita campo extra; input de borda |
| `route.ts` | 401 sem sessão; happy sem identificador interno exposto | 400 / 403 / 404 conforme autorização |
| worker | happy path; cancelamento | shutdown gracioso; falha do provedor (retry / DLQ) |
| serviço | comportamento de cada caminho público | erro do provedor externo; idempotência |
| schema de input público | rejeita campo extra (`.strict()`) | id malformado |

"Auth antes do efeito" é o teste mais importante de qualquer mutação: prove que o efeito **não acontece** quando a auth falha, não só que retorna erro.

## Padrões de mock

{{TODO:mocks}}

> Preencher no init (Ato 5): como mockar auth/sessão, banco e serviços externos neste projeto —
> nomes reais dos módulos e helpers.

Independente dos nomes:

- Mocke a **função** de fronteira, não o módulo inteiro. Mock do módulo de auth inteiro esconde regressão em tudo que não é a sessão.
- Use o helper tipado do runner (`vi.mocked(fn)`), nunca `as any` em mock.
- Nunca mocke função pura — chame a real.
- Limpe mocks entre testes na suite que compartilha mock.

## Anti-patterns

- **Acoplado à implementação** — mocka colaborador interno, testa método privado, ou verifica por canal lateral (consulta o banco em vez de usar a interface). O sinal: o teste quebra num refactor sem o comportamento mudar.
- **Tautológico** — a asserção recalcula o esperado do mesmo jeito que o código (`expect(add(a,b)).toBe(a+b)`), então passa por construção e nunca discorda. O esperado tem que vir de fonte independente: literal conhecido, exemplo trabalhado, a spec.
- **Fatia horizontal** — todos os testes, depois toda a implementação. Verifica comportamento imaginado e trava a estrutura do teste antes de entender a implementação.
- **Asserção só na chamada** — `toHaveBeenCalledWith` sem asserção sobre o resultado testa implementação, não comportamento.
- **Asserção vaga** — `toBeTruthy()` onde havia valor concreto possível.
- **Perseguir número de cobertura.** Cobertura alta com asserção trivial é sinal baixo; o gate de CI já cuida do número.

## When stuck

- Não consegue testar sem mockar meio mundo → sinal de que o seam está errado, não que precisa de mais mock. Suba o seam.
- Teste passa mas você não confia → inverta um booleano na implementação. Se o teste continua verde, o branch não está exercitado.
- Não sabe se é unit ou integração → tem I/O real ou constraint de banco no caminho? integração. Senão, unit.
- Teste flaky → é mock não-determinístico ou dependência de tempo/ordem. Conserte a causa; `retry` esconde o problema.
