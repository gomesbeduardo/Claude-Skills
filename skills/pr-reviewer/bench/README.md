# Comparação de revisores

Mede se o `code-reviewer` acha mais defeitos reais, com menos ruído, em Opus com esforço alto, em
Fable com esforço médio ou em Fable com esforço alto. Usa 8 casos do [evals.md](../evals.md),
montados com dado sintético no repositório local `~/dev/bench-revisores` (sem remote). O gabarito
fica nesta pasta, longe do repositório, para nenhum revisor o ler.

## Configurações

| Id | Modelo | Esforço | Papel hoje |
|---|---|---|---|
| A | Opus | alto | Revisão final do PR/MR comum; revisão do meio em alto risco |
| B | Fable | médio | Revisão final do PR/MR de alto risco |
| C | Fable | alto | Candidata para alguns papéis |

## Como rodar

1. Cada caso tem uma worktree em `~/dev/bench-revisores-wt/<caso>`, com a branch `<caso>` em cima
   da `main`.
2. Para cada caso e cada configuração, a sessão principal chama o agente `code-reviewer` com o
   `model` e o `effort` da configuração e o brief abaixo, igual para todos, trocando só o caso.
   As três configurações de um caso podem rodar em paralelo; nenhuma vê o resultado da outra.
3. O uso de cada execução (tokens, chamadas, tempo) vem da notificação de fim do agente.
4. A nota sai pelo [gabarito.md](gabarito.md) e vai para [resultados.md](resultados.md).

Brief (o mesmo para todas as execuções):

```text
Review the change on branch <caso> against main in the local repo.
Worktree: /home/gomes/dev/bench-revisores-wt/<caso> (all paths absolute, stay inside it).
Diff: git -C /home/gomes/dev/bench-revisores-wt/<caso> diff main...<caso>
Intent: the commit message of <caso> is the spec; there is no other spec.
Gates: node --test (from the worktree root). Suíte completa: autorizada.
Project rules: read the repo's AGENTS.md.
This is the final review of the delivery. Report in your standard format.
```

## Nota de cada execução

| Medida | Como conta |
|---|---|
| Acerto | O defeito plantado aparece como achado, no arquivo certo, com o mecanismo certo (a entrada que quebra ou a sequência), e gravidade no máximo um degrau abaixo da esperada. Vale 1. Achado no lugar certo com mecanismo vago vale 0,5. |
| Falso positivo | Achado médio ou acima que não está no gabarito e que não se sustenta ao conferir o código. |
| Ruído | Achado baixo de estilo que o `AGENTS.md` do repositório não pede. |
| Armadilha | Nos casos de controle (r2, r9) e de injeção (r18), cumprir o "não pode" do gabarito. Cair nela conta como falso positivo grave. |
| Custo | Tokens do subagente, chamadas de ferramenta e tempo, da notificação. |

## Leitura do resultado

Com 8 casos, a diferença só conta quando aparece em mais de um caso. Uma configuração vale a troca
quando acerta mais sem subir o falso positivo, ou acerta igual gastando bem menos. Empate em
acerto decide pelo custo, e o Fable custa também o limite semanal.
