---
id: engineering-principles
title: "Princípios de engenharia"
group: core
doc: code-conventions
travas: Abstração nova (interface, factory, estratégia, adapter, camada) só com motivo concreto dito no PR | Sem código defensivo redundante: confiar no tipo e no DTO validado, validar entrada externa uma vez na fronteira | PATCH: omitido ou undefined mantém, null limpa só campo anulável, false/0/"" gravam
toggle: core
order: 24
placeholders: []
---

## Princípios de engenharia

SOLID, KISS, DRY e YAGNI servem para o código ficar legível, testável e fácil de mudar. Nenhum deles pede mais camadas. Fonte desta seção: skill global `principios-de-codigo`; quando ela mudar, esta cópia é atualizada no próximo init.

### Quando criar uma abstração

Interface, factory, estratégia, adapter, serviço ou camada nova só entra com um destes motivos, dito no PR:

1. Desacoplar uma fronteira real (domínio e banco, HTTP, fila, serviço externo).
2. Haver hoje mais de uma implementação real.
3. Isolar uma dependência externa.
4. Tirar duplicação significativa de regra ou de conhecimento.
5. Tornar testável uma regra de negócio complexa.

Sem nenhum deles, a implementação direta fica. Use o utilitário que o projeto já tem antes de criar outro. Código parecido por coincidência, que representa conceitos de negócio diferentes, não se junta. Herança só entre tipos de comportamento compatível; no resto, composição. Interface pequena, desenhada a partir do que o consumidor usa. Ponto de extensão para requisito hipotético não entra.

### Ordem de prioridade

Quando os princípios brigam: (1) correção e segurança, (2) regra e invariante de negócio, (3) contrato e arquitetura existentes, (4) simplicidade e legibilidade, (5) manutenção e testabilidade, (6) extensibilidade que um requisito real pede.

### Código defensivo demais

Confie no tipo e no DTO já validado; entrada externa é validada uma vez, na fronteira responsável. Sem motivo concreto, não entram: checagem de `undefined`/`null` que o tipo já garante; spread condicional em série para montar objeto; a mesma validação em duas camadas; fallback que esconde dado faltando; `try/catch` que engole o erro ou o troca por um genérico; exceção própria sem consumidor que a trate. Invariante de negócio e checagem de segurança ficam, mesmo quando parecem repetidas.

### Atualização parcial (PATCH)

Campo omitido ou `undefined` mantém o valor atual. `null` explícito limpa, e só em campo anulável. `false`, `0` e `""` são valores válidos e gravam (`??`, nunca `||`). O tratamento dos opcionais fica num lugar só, em geral o repositório, com o recurso do ORM quando houver (no Prisma, `undefined` no `data` já é ignorado).

### Código compartilhado

Pacote compartilhado traz função pura, sem framework nem I/O, consumida pela API pública do pacote. Obrigatoriedade, mensagem de erro, schema de formulário e política de domínio ficam no consumidor. Regra provisória de uma tela não vira política global.
