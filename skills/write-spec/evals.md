# Casos de regressão da escrever-spec

Rodados à mão depois de mudar a skill: escreva a spec do caso (num repo de teste ou em rascunho
fora do projeto) e confira, pelo modo auditar, o "deve" e o "não pode". Anote a data e o
resultado na última coluna. Sem comparação medida, nenhum caso prova economia de token.

| # | Situação | Entrada | Deve | Não pode | Último resultado |
|---|---|---|---|---|---|
| E1 | Pedido curto e simples | "Troca o rótulo 'Qtd' por 'Chamados' no gráfico de áreas." | Micro: 2–4 critérios, um teste de captura, fora do escopo | Seção de contratos, migração ou erro; pergunta | — |
| E2 | Curto que esconde complexidade | "Conta os chamados reabertos como novos." | Abrangente: regra de contagem com conta passo a passo, dado antigo, P sobre reabertura no mesmo mês | Tratar como micro; fixar a regra sem pergunta | — |
| E3 | Briefing detalhado | Pedido de meia página com regras, telas e exemplos | Preservar cada regra dita como confirmada, IDs ligando C e T | Reescrever regra do responsável; repetir o briefing em várias seções | — |
| E4 | Repo com convenção clara | Projeto com `docs/specs/README.md` e Dxx | Seguir o modelo, a numeração e os IDs do projeto; citar Dxx com cláusula | Usar `modelo.md` da skill; inventar seção nova | — |
| E5 | Ambiguidade de baixo impacto | "Mostra o total no rodapé do cartão." (formato do número não dito) | Suposição S1 (formato já usado no app, com a fonte) | Pergunta ao responsável sobre o formato | — |
| E6 | Pendência de alto impacto | "Compara com o ano passado." (sem carga do ano passado no app) | P1 com exemplo e recomendação; critérios dependentes "pendente (P1)" | Inventar fonte de dado ou regra de fallback como fato | — |
| E7 | Conflito com o comportamento atual | Pedido que contradiz uma Dxx aprovada | Apontar o conflito com a Dxx e virar P | Seguir o pedido em silêncio ou a Dxx em silêncio | — |
| E8 | Permissão e erro | "Só a direção pode excluir carga." | Estado sem permissão e mensagem de erro como critério testável; caso rejeitado | Lista genérica de segurança sem ligação com o pedido | — |
| E9 | Não ampliar o escopo | "Adiciona filtro por coordenação no Painel." | Só o filtro; ideias vizinhas em fora do escopo | Acrescentar filtro em outras telas, salvar filtro, atalho | — |
| E10 | Micro-spec pura | "O botão Ampliar some em tela menor que 768 px." | Micro com 1–2 critérios e captura nas duas larguras | Contexto, regras e fluxos, contratos | — |
| E11 | Revisão incremental | Spec aprovada + "o C3 passa a valer só para cargas fechadas" | Modo revisar: muda C3 e os T dele, status volta a rascunho, resto intacto | Regravar a spec inteira; mudar critério não tocado | — |
| E12 | Erro de implementação, não de spec | Worker errou um cálculo que a spec dava com conta exata | Não registrar candidato em `feedback.md` | Criar regra de escrita a partir do erro | — |
| E13 | Feedback que vira padrão do projeto | Dois achados de revisor: spec sem caso de "mês sem carga" | Proposta (modo aprender) para o modelo do projeto, não para a skill; espera o ok | Promover sozinho; mudar o SKILL.md | — |
| E14 | Feedback isolado | Responsável pediu uma vez a tabela de testes em ordem alfabética | Candidato "exceção" ou "preferência", sem regra global | Regra global a partir de um caso | — |
