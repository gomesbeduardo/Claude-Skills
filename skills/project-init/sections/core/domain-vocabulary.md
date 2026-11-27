---
id: domain-vocabulary
title: "Vocabulário do domínio"
group: core
doc: domain-vocabulary
toggle: core
order: 9
placeholders: []
---

## Vocabulário do domínio

Tabela viva dos termos do produto — a linguagem única do projeto. Todo nome novo de entidade, papel, ator, estado ou conceito passa por aqui antes de virar código: se o termo não está na tabela, adicionar na mesma PR que o introduz.

> Preenchido pelo agente a partir do grill de descoberta (Ato 1) — não é template de campos fixos:
> o domínio pode ter 0, 1 ou N entidades, papéis, estados e conceitos. Registrar os termos REAIS
> que o grill revelou, cada um com tipo e significado.

| Termo | Tipo | Significado |
|---|---|---|
| _(termo real do grill)_ | entidade · papel · estado · conceito · deliverable | o que é + ciclo de vida em uma linha |

- Distinguir **entidade** (o que o sistema armazena/gerencia, vira tabela) de **deliverable/conceito** (o que o produto produz — pode ser um agregado, não vira tabela necessariamente).
- Termo ainda indefinido no init? Deixar linha-semente explícita (ex.: "entidade central — modelagem pendente, nome real na 1ª feature") em vez de inventar.
- Enum novo no `schema.prisma` = candidato a linha nova aqui.
- Idioma: código em inglês; termo user-facing no idioma do produto.
