---
name: escrever-spec
description: Use ao escrever, revisar ou auditar uma spec (docs/specs/NNN-nome.md ou onde o projeto disser), e quando o responsável pedir /escrever-spec. Padrão da spec como contrato de comportamento e escopo — profundidade proporcional ao risco, fato separado de suposição e pendência, critérios verificáveis, auditoria antes de entregar. Não planeja nem codifica; quem escreve e quem aprova estão na time-de-agentes.
---

# Escrever spec — contrato de comportamento e escopo

A spec diz o que deve acontecer, o que não entra e o que ainda não se sabe, para o worker
implementar sem tomar decisão de produto. Não é plano de código: plano, fatias e brief ficam na
skill `time-de-agentes`, assim como quem escreve (sessão principal ou `spec-writer`/Fable), o
grilling, o teto de tamanho e a aprovação.

**O projeto vence esta skill** em seções, numeração, status, IDs e índice (`docs/specs/README.md`
ou o que o `CLAUDE.md` disser). Projeto sem modelo: use `modelo.md` desta pasta.

## Modos

- **Escrever** (padrão): spec nova, pelo processo abaixo.
- **Revisar:** muda uma spec existente. Preserve o que está confirmado e mude só o necessário,
  com poucos `Edit`, ajustando os testes de aceite que a mudança toca. Spec aprovada volta a
  "rascunho" e é reaprovada; nunca em silêncio.
- **Auditar:** só lê e devolve os achados da § Auditoria, cada um com seção e trecho. Não edita.
- **Aprender:** lê `feedback.md` e propõe mudança no padrão (§ Aprendizado). Só nesse modo o
  feedback é lido.

## Profundidade

Decida pelo risco e pela incerteza, não pelo tamanho do pedido: uma linha sobre contagem pode
pedir spec abrangente, e uma troca de rótulo não ganha seção para encher o modelo. O nível não
aparece no texto.

| Nível | Quando | O que entra |
|---|---|---|
| Micro | mudança isolada de tela ou texto, sem regra nem dado novo | pedido, problema em 1–2 frases, 2–4 critérios, testes de aceite, fora do escopo, só as perguntas que decidem |
| Padrão | fluxo, estados, validação, filtro, mais de uma tela | + regras e fluxos, estado vazio e de erro, casos de borda |
| Abrangente | regra de negócio, cálculo, contagem, modelo de dados, área sensível, integração | + contrato e formato, dado antigo e migração, compatibilidade, falha e recuperação, a conta passo a passo |

## Processo

1. **Intenção.** Copie o pedido literal. Tire dele o problema, quem usa, o resultado esperado e
   as restrições ditas.
2. **Terreno, só o que importa.** Confirme o comportamento atual, as decisões (Dxx, ADR) e as
   specs vizinhas que a mudança toca: grafo do projeto ou busca, e `explorer` se passar de 2–3
   arquivos. Não explore o repo inteiro.
3. **Classifique o que sabe:**
   - **Confirmado:** dito pelo responsável ou visto no código, doc ou decisão (cite a fonte
     quando não for óbvia).
   - **Inferido:** suposição conservadora de baixo impacto, escrita como suposição, nunca como
     fato.
   - **Pendente:** muda comportamento, dado, custo, compatibilidade ou arquitetura e ninguém
     fixou. Vira pergunta aberta (P1, P2…) com exemplo concreto e recomendação; o critério que
     depende dela fica marcado "pendente (P1)".

   O que o código, um padrão do projeto ou uma decisão responde não vira pergunta.
4. **Escopo.** O que entra e o que fica fora, explícitos. Nada "útil" que não foi pedido: ideia
   boa fora do pedido vai para fora do escopo ou vira pergunta.
5. **Critérios de aceite** (§ Escrita).
6. **Testes de aceite.** Uma linha por caso: dado exato, ação, resultado exato, tipo e arquivo de
   teste. Caminho feliz, vazio, limite, dado antigo, erro e pelo menos um caso rejeitado, na
   proporção do nível. Conta passo a passo quando calcula.
7. **Como, só se precisar.** Contrato, formato, persistência ou padrão técnico entra quando já
   está decidido (ADR, código) ou quando a falta dele obrigaria o worker a decidir produto.
   Marque o que é decisão existente e o que é recomendação. Nada de arquivo, função ou lib sem
   fundamento.
8. **Auditoria** (abaixo), corrigindo antes de entregar.
9. **Gravar e indexar** no lugar e com o status do projeto ("rascunho"), com a linha no índice.
10. **Relatório** (§ Saída).

**Perguntas:** só a sessão principal fala com o responsável (grilling por modal, como diz a
`time-de-agentes`). Pedido de uma linha não vira entrevista longa: escreva a melhor primeira
versão e pergunte só o que decide, em lote. Baixo impacto vira suposição; decisão material vira
pergunta.

## Escrita

- Critério binário, observável, dito uma vez, com a forma de verificar (teste, captura,
  comando). Given/When/Then quando há regra ou estado; frase direta quando fica mais claro.
- Palavra vaga vira comportamento: "rápido", "intuitivo", "robusto", "corretamente",
  "adequado", "amigável" viram uma condição que se mede ou se vê.
- Os IDs (C1, T1, P1, ou os do projeto) ligam critério, teste e pendência. Referencie o ID em
  vez de repetir o requisito em outra seção.
- Requisito de produto separado de preferência técnica.
- Autocontida: o worker não viu a conversa. Decisão do grilling entra no texto com o que ela
  decide; contexto externo só por referência necessária (Dxx com uma cláusula).
- Sem histórico de rodadas, justificativa longa nem placeholder (TBD, "igual ao item N").

## Auditoria

Antes de entregar, e no modo auditar. Item que falha: corrija, ou declare o bloqueio no
relatório. Nada de nota média escondendo item crítico.

**Mecânica** (busca no arquivo):
- Tamanho dentro do teto do projeto.
- Placeholder e palavra vaga:
  `TBD|TODO|a definir|igual ao item|rápid|intuitiv|robust|corretamente|adequad|amigáve`.
- Todo C tem pelo menos um T; todo T aponta um C; todo "pendente" aponta um P que existe.

**Julgamento:**
1. Intenção: problema e resultado claros?
2. Escopo: entra e fora explícitos, nada acrescentado sem pedido?
3. Precisão: cada critério tem uma leitura só e se verifica?
4. Completude proporcional: as bordas e os erros do nível estão cobertos?
5. Consistência: sem contradição interna nem com ADR, Dxx ou spec vizinha?
6. Honestidade: suposição e pendência marcadas, nenhum inferido escrito como fato?
7. Autonomia: um worker sem a conversa implementa sem decidir produto?
8. Economia: cada seção reduz incerteza ou ajuda a validar? Corte o resto.

## Saída

Caminho e tamanho; o nível, numa frase; pendências (P) com exemplo e recomendação; suposições,
com onde aparecem; o que não deu para verificar. Com pendência que bloqueia critério, não diga
"pronta para implementar"; aprovada, só pelo responsável.

## Aprendizado

O padrão melhora por feedback real, registrado em `feedback.md` desta pasta, que **não** se lê
ao escrever spec.

- **Quem registra:** a sessão principal, numa linha (formato no topo do arquivo), quando o
  responsável corrige a spec (escopo, qualidade, formato); o worker devolve `NEEDS_CONTEXT` ou
  decide produto por lacuna da spec; o revisor acha ambiguidade, contradição ou critério não
  testável que vem da spec; um aceite falha porque a spec não traduziu o pedido.
- **Não registra:** erro de implementação com spec clara; decisão que vale só para uma spec
  (fica nela); dado sensível.
- **Escopo do candidato:** global (vale em qualquer projeto), preferência do responsável,
  projeto (vai para o modelo do projeto, não para esta skill) ou exceção (não generaliza).
- **Promoção, só no modo aprender:** dois casos parecidos disparam uma proposta, não a
  promoção. A proposta diz a regra, a evidência, o conflito com regras atuais e onde entra
  (esta skill, o modelo do projeto, `evals.md`). Entra só com o ok do responsável; a regra
  promovida ganha um caso em `evals.md`, e as linhas viram "promovido dd/mm".
- Linhas resolvidas há mais de ~3 meses vão para `feedback-arquivo.md`.

## Avaliação

`evals.md` tem os casos de regressão, rodados à mão depois de mudar esta skill: escreva a spec
do caso e confira o "deve" e o "não pode" pelo modo auditar. Sem comparação medida, não afirme
que a skill economiza token ou retrabalho.

## Sinais de que saiu do padrão

- A spec traz plano de fatias, nome de função ou lib sem fundamento.
- Pergunta sobre detalhe que o código responde ou de baixo impacto.
- Suposição escrita como fato; critério "pendente" sem P.
- Seção vazia ou genérica só para seguir o modelo.
- Funcionalidade que ninguém pediu.
- Editou esta skill ou o modelo do projeto fora do modo aprender.
