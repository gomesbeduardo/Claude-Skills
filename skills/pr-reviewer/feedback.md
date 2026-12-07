# Feedback da pr-reviewer — candidatos a aprendizado

Não é lido ao revisar; só no modo **aprender**. Uma linha por candidato, a mais nova em baixo.
Quem registra, o que não entra e como se promove: § Aprendizado do `SKILL.md`.

- **Classe:** válido · falso positivo · preexistente · duplicado · sem ação · preferência ·
  escapou (bug que a revisão não achou) · risco aceito · incerto.
- **Origem:** classificação do responsável · discussão do PR/MR com motivo · bug depois do merge
  · caso de `evals.md`.
- **Escopo:** global · projeto · preferência · exceção.
- **Status:** aberto · proposto dd/mm · promovido dd/mm · descartado dd/mm (motivo).

| Data | Projeto e PR/MR | Achado (id, gravidade) | Classe | Origem e evidência (curta) | Escopo | Status |
|---|---|---|---|---|---|---|
| 29/10 | arq_sis_micro-servico feat/g1-gateway (sem PR) | 1, alto: Admin API do Kong DB-less publicada em 0.0.0.0 e chamada de "só leitura" | válido | responsável aprovou loopback e reaprovar a R6 da spec 001; a premissa errada estava na spec | projeto | aberto |
| 07/12 | assinatura feat/AAS-1976-colaboradores-buk (sem MR) | 1, médio: carga BUK sem prazo total (20 × 90 s em série) | válido | responsável fixou prazo total de 45 s e incluiu retry com backoff; a spec (D2/D7) aprovou só timeout por chamada | projeto | aberto |
| 07/12 | assinatura feat/AAS-1976-colaboradores-buk (sem MR) | preexistente: XML cru do WS em public/logs com bukToken | risco aceito | responsável: "Log é coisa antiga. Segue." | exceção deste PR | aberto |
