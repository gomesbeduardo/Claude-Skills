---
name: principios-de-codigo
description: Critério para criar abstração, ordem de prioridade quando SOLID, KISS, DRY e YAGNI brigam, checklist de código defensivo demais e semântica de PATCH (omitido, undefined, null). Use ao implementar, refatorar ou revisar código. O worker e o code-reviewer a carregam pelo cabeçalho.
---

# Princípios de código

Vale para quem escreve código (o `worker`, ou a sessão principal em área sensível) e para quem
revisa. Quando o projeto tem regra escrita diferente (`CLAUDE.md`, `AGENTS.md`, `.claude/rules/`),
a do projeto vence.

## Quando criar uma abstração

SOLID, KISS, DRY e YAGNI servem para o código ficar legível, testável e fácil de mudar. Nenhum
deles pede mais camadas. Interface, factory, estratégia, adapter, serviço ou camada nova só entra
com um destes motivos, e o motivo aparece no relatório:

1. Desacoplar uma fronteira real (domínio e banco, HTTP, fila, serviço externo).
2. Haver hoje mais de uma implementação real.
3. Isolar uma dependência externa.
4. Tirar duplicação significativa de regra ou de conhecimento.
5. Tornar testável uma regra de negócio complexa.

Sem nenhum deles, a implementação direta fica. Além disso:

- Use a abstração e o utilitário que o projeto já tem antes de criar outro.
- Reuso: antes de escrever helper ou utilitário (formatar, converter, validar, agrupar), procure no
  repo por ele. Faça `grep -rn` pelo nome provável e por sinônimos (`format`, `parse`, `to...`),
  e olhe as pastas `utils/`, `lib/`, `shared/` e o pacote compartilhado. Se existe, reuse. Se o
  diff acabou com duas cópias da mesma lógica, consolide numa só.
- Código parecido por coincidência, que representa conceitos de negócio diferentes, não se junta.
- Herança só entre tipos de comportamento compatível; no resto, composição. A implementação cumpre
  o contrato: não aperta a entrada, não afrouxa a saída, não lança erro que o contrato não prevê.
- Interface pequena, desenhada a partir do que o consumidor usa. Uma interface por classe, sem
  ganho de fronteira, não entra.
- Ponto de extensão, configuração ou opção para requisito futuro hipotético não entra.
- Cadeia de condicionais que cresce a cada comportamento novo pede mapa ou polimorfismo. Dois casos
  estáveis num `if` continuam num `if`.
- Lógica de negócio fica fora de HTTP, persistência e validação de entrada. Classe ou função
  minúscula criada só para separar responsabilidade, sem ganho de leitura ou de teste, não entra.
- Dependência obrigatória entra pelo construtor. Dependência concreta dentro de um módulo coeso é
  aceitável quando desacoplar não traz ganho.

## Ordem de prioridade

Quando os princípios brigam, nesta ordem:

1. Correção e segurança.
2. Regra e invariante de negócio.
3. Contrato e arquitetura que já existem.
4. Simplicidade e legibilidade.
5. Manutenção e testabilidade.
6. Extensibilidade que um requisito real pede.

## Código defensivo demais

Confie no tipo e no DTO já validado. Entrada externa ou não confiável é validada uma vez, na
fronteira responsável por ela. Sem motivo concreto, estes não entram:

- Checagem de `undefined` ou `null` em valor que o tipo já garante.
- Spread condicional em série para montar objeto (`...(a && { a }), ...(b && { b })`).
- A mesma validação em duas camadas.
- Valor de fallback que esconde dado faltando.
- `try/catch` que engole o erro, relança sem acrescentar nada ou troca o erro por um genérico.
- Exceção própria sem nenhum consumidor que trate o tipo dela.

Invariante de negócio e checagem de segurança ficam, mesmo quando parecem repetidas.

## Eficiência

Vale o que o diff acrescenta, na medida do dado real:

- Busca dentro de laço (`find`, `filter`, `includes` numa lista a cada volta) onde um `Map`, `Set`
  ou índice montado uma vez antes do laço resolve.
- Trabalho repetido: a mesma consulta ao banco ou a mesma conta dentro de laço (N+1) ou a cada
  render; calcule ou busque uma vez e reaproveite.
- Proporção: lista pequena e fixa, ou caminho que roda uma vez, fica como está. Microotimização
  sem motivo medido ou concreto não entra.

## Limite do conservadorismo

Mudança segura não se recusa por causa de caso que o domínio não produz (id duplicado onde o id é
único, valor negativo onde só existem positivos). Faça a mudança e escreva a premissa no relatório
("assumi id único porque ..."). A exceção são as armadilhas em que o comportamento muda com entrada
real: PATCH que distingue omitido de `null`, validação de fronteira, modo de arredondamento,
ordem e estabilidade de ordenação, fuso. Nelas, a mudança que altera o resultado não passa, mesmo
que pareça equivalente.

## Nunca simular sucesso

Fora de arquivo de teste, nada de sessão, token, usuário ou resposta de sucesso falsos, nem
atrás de flag de desenvolvimento. Caminho que ainda não existe falha de forma explícita. Token
secreto que chega pela URL (redefinição de senha, confirmação, convite) não é copiado para
storage, cookie, log, telemetria nem mensagem de erro.

## Atualização parcial (PATCH)

- Campo omitido ou `undefined` mantém o valor atual.
- `null` explícito limpa o campo, e só em campo anulável.
- `false`, `0` e `""` são valores válidos e gravam. Use `??`, nunca `||`, para decidir o padrão.
- O tratamento dos campos opcionais fica num lugar só, em geral o repositório, com o recurso do ORM
  quando houver: no MikroORM, `em.assign(entity, dto, { ignoreUndefined: true })`; no Prisma,
  `undefined` no `data` já é ignorado.

## Código compartilhado entre aplicações

Pacote compartilhado traz função pura, sem framework nem I/O, consumida pela API pública do pacote
(nada de import profundo). Obrigatoriedade, mensagem de erro, schema de formulário ou de contrato e
política de domínio ficam no consumidor. Regra provisória de uma tela não vira política global.

## Na revisão

Só é achado o que o diff acrescentou ou piorou:

- Abstração sem nenhum dos cinco motivos acima: médio.
- Item da lista de código defensivo demais: médio.
- Helper novo que duplica um que o repo já tem, ou busca em laço e consulta repetida que o diff
  introduziu em dado de tamanho real: médio.
- Sucesso simulado fora de teste, ou token da URL gravado em storage, log ou telemetria: crítico.
- PATCH que confunde omitido com `null`, ou que grava `false`, `0` ou `""` como vazio: alto, e
  crítico quando apaga ou corrompe dado.

A falta de abstração não é achado. Abstração e generalidade que o contexto não pede não se cobram
(rubrica da skill `pr-reviewer`).
