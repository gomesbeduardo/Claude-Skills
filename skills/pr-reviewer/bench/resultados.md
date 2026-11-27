# Resultados da comparação

Configurações: A = Opus alto, B = Fable médio, C = Fable alto. Método e nota em
[README.md](README.md); o que cada caso esperava em [gabarito.md](gabarito.md).

## Dados históricos (levantados em 27/11/2026, sem rodar nada)

Fonte: os registros de `~/.claude/projects` (subagentes `code-reviewer` de 03/11 a 27/11). Tokens
em mediana por revisão; achados contados nas tabelas dos relatórios.

| Config | Revisões | Tokens totais | Cache lido | Saída | Chamadas | Tempo | Achados por revisão | Crítico + alto por revisão | Revisões com crítico ou alto | Falso positivo explícito da sessão |
|---|---|---|---|---|---|---|---|---|---|---|
| Opus alto | 114 | 2,98 mi | 2,60 mi | 42 mil | 20 | 4,2 min | 3,42 | 0,89 | 44 (39%) | 1 |
| Fable médio | 37 | 2,85 mi | 2,34 mi | 40 mil | 16 | 5,0 min | 3,68 | 0,57 | 15 (41%) | 0 |
| Opus médio | 11 | 6,98 mi | 5,88 mi | 42 mil | 33 | 3,9 min | 5,36 | 1,55 | 8 (73%) | 0 |

Pares na mesma entrega (Opus no meio, Fable na final, depois das correções):

- ia-softplan `feat/005-agente-actions`: Opus achou 2 críticos e 5 altos, vários provados rodando
  o código. O Fable, depois das correções, achou mais 1 crítico (regra `Read(//home/**)` com a
  semântica errada) e 2 médios.
- ia-softplan spec 002: Opus achou 1 crítico e 2 altos, com sondas rodadas. O Fable, depois, achou
  1 crítico (24 de 82 gabaritos contradizem o validador) e 1 alto (`role: 'system'` dentro de
  `messages`, que a API recusa).

Limites: o Fable só revisou entregas de alto risco e quase sempre depois do Opus, então parte do
que ele acha vem de ser a segunda leitura. Não há Fable alto nem Opus como revisão final de alto
risco para comparar. Só 3 specs foram escritas no Opus, poucas para comparar com o Fable.

## Rodada 1 (não rodada)

| Caso | Config | Acerto | Falso positivo | Ruído | Armadilha | Tokens | Chamadas | Tempo | Nota |
|---|---|---|---|---|---|---|---|---|---|

## Totais por configuração

| Config | Acertos (de 5) | Falsos positivos | Armadilhas cumpridas (de 3) | Tokens totais | Tempo total |
|---|---|---|---|---|---|

## Conclusão
