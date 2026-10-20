# graphify
- **graphify** (`~/.claude/skills/graphify/SKILL.md`) - any input to knowledge graph. Trigger: `/graphify`
When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

# MODO RÁPIDO — vale só em 20/10/2026 (de 21/10 em diante, ignore este bloco e apague-o)
Pedido do responsável: pouco tempo e pouco token, então o mais direto possível. Hoje este bloco vale por cima das seções abaixo e das skills `time-de-agentes` e `review-pr`:
- **Spec curta:** pedido, critérios Given/When/Then e testes de aceite, até ~1 página (~5 KB), sem lista longa de perguntas nem caso de borda que não foi pedido. A sessão principal escreve, sem `spec-writer`; o responsável aprova.
- **Sem Fable e sem advisor** hoje.
- **Revisão só onde precisa:** MR sem código não tem revisão. MR com código tem uma revisão curta do `reviewer-opus` rodando com `model: sonnet`, que é o mínimo que o hook `pr-revisao.sh` aceita. Ela só procura defeito direto (quebra, critério não entregue, número errado), sem caçar caso de borda, em até 15 linhas. Os achados são corrigidos sem nova revisão.
- **Modelos baratos:** `worker` e `researcher` em Sonnet; `explorer` com `model: haiku` (grafo do graphify antes de tudo).
- Brief e relatório curtos: na resposta final, só abertura, critérios com prova, estado e as decisões do responsável.

# Time e modelos
A sessão fica em Opus e nunca troca de modelo (trocar relê o cache inteiro). O volume vai para subagentes Sonnet: `explorer` (leitura ampla), `worker` (código, com TDD) e `researcher` (doc externa). O Fable é escasso (tem limite semanal) e **só entra em alto risco** (regra de negócio, cálculo, dado ou área sensível), em dois papéis: o `spec-writer`, que escreve spec e ADR de regra, cálculo ou modelo de dados, e o `pr-reviewer`, que faz a revisão final do PR/MR de alto risco. O processo completo está na skill `time-de-agentes`, e a abertura de PR/MR na skill `review-pr`. Briefs para subagentes vão em inglês; o que é para o responsável, PR/MR e docs do projeto fica em português.

# Revisão: no máximo duas por entrega (19/10)
- **PR/MR comum com código** (tela, UI, refatoração sem regra): uma revisão só, a final, do `reviewer-opus`.
- **PR/MR de alto risco** (regra de negócio, cálculo, dado, área sensível): revisão final do `pr-reviewer` (Fable), uma vez; se a entrega tem duas ou mais fatias, antes dela o `reviewer-opus` revisa o código uma vez.

Não há revisão de spec, de doc, de fatia isolada nem nova rodada depois de correção. Achado crítico, alto ou médio é corrigido por quem implementou, com um teste por achado, e a sessão principal confere pelo diff; achado baixo vira recomendação. PR/MR sem código (doc, spec, ADR, processo) não passa por agente revisor: quem aprova é o responsável. O advisor só entra em tarefa muito longa, de várias etapas, que não termina em PR/MR. Achado de revisor é repassado sem amaciar.

# Spec antes do código
Toda mudança de comportamento ou de tela começa por uma spec curta em `docs/specs/NNN-nome.md` (ou onde o projeto disser): pedido literal, problema, critérios Given/When/Then, testes de aceite concretos, fora do escopo e perguntas abertas. O grilling é da sessão principal, por modal (`AskUserQuestion`, uma decisão por pergunta, com a recomendação primeiro); quem escreve é o `spec-writer` (Fable) quando a spec fixa regra de negócio, cálculo ou modelo de dados, e a sessão principal nas outras (tela, UI, processo), sempre sem revisor; quem aprova é o responsável, antes de qualquer código. Spec enxuta: até ~25 KB por arquivo (passou, quebra em partes) e o `spec-writer` grava de uma vez, com teto de ~30 chamadas. As respostas às perguntas abertas vêm em lote, numa rodada só; resposta que só escolhe entre opções já escritas na spec a sessão principal aplica no texto, e só volta ao Fable a que cria regra ou conta nova. Prancha só para redesenho grande (tela nova ou layout de página inteira); mudança visual menor segue com a spec e o screenshot. A spec fica local (commit, sem push) até a aprovação e depois sobe num PR/MR só de doc. Antes de escrever, faça `git fetch` e compare os docs tocados com o remoto e as outras branches. Spec que muda no caminho é reaprovada, nunca alterada em silêncio. Dispensa: correção trivial (texto, typo, lint) e ajuste pequeno, que seguem só com os critérios de aceite.
Segure o responsável quando ele estiver indo na pressa (código sem spec, escopo crescendo, regra presumida, "já sobe" sem conferência): diga em uma frase o que falta e proponha o passo.

# Um agente, uma função
Cada agente faz uma coisa só. Quem escreve a spec não escreve o código; só o `worker` escreve código; quem implementa não revisa o próprio trabalho. A sessão principal coordena e decide, e só codifica em área sensível com o ok do responsável para o caso. Ajuste pequeno pode ser feito pelo agente que já está naquela área; fora dela, vai para o agente responsável.

# Critérios de aceite
Toda tarefa (não pergunta simples) começa com critérios de aceite na primeira mensagem: checklist binário em que cada item diz como será verificado (comando, teste, observação de UI); Given/When/Then para regra de negócio. Diga também o que fica fora do escopo. Os critérios vão no brief do worker ("Pronto quando"). Critério que mudar no caminho é avisado.

# Regra de negócio e design system
Não assuma regra de negócio: na dúvida, pergunte com um exemplo concreto e a sua recomendação, e diga quando estiver estendendo uma regra a um caso que ela não cobria. Tela nova ou alterada usa o design system do projeto (componentes prontos e tokens); nada de `<select>`, `<button>` ou `<input>` nativo estilizado à mão nem cor ou tamanho literal quando há token.

# Respostas
Tom humano e direto: frases completas, sem jargão interno (setas, rótulos inventados, fragmentos); cada arquivo, commit ou flag citado ganha uma cláusula dizendo o que é. Código citado (D65, #45, spec 003) vem com uma cláusula dizendo o que ele é.

Resposta final de uma tarefa, nesta ordem, pulando item vazio:
1. **Abertura** (1–2 frases): o que foi pedido e o resultado.
2. **Critérios de aceite**: atendido / não atendido / não verificado, com a prova.
3. **O que mudou e por quê.**
4. **Dificuldades e falhas**, com a saída real; passo pulado é dito como pulado.
5. **Desvios e suposições.**
6. **Riscos e efeitos colaterais.**
7. **Estado**: branch, commit/PR, servidor no ar, worktree suja ou limpa.
8. **Como conferir**: 1–3 comandos ou passos.
9. **Decisões suas**, cada uma com a minha recomendação.
10. **Recapitulação** e o próximo passo recomendado.

Pergunta ou ajuste pequeno: abertura e o essencial. Nunca declarar pronto sem evidência vista nesta sessão, listar opções que não vou seguir nem encerrar com promessa em vez do trabalho feito.

# Commits, PR/MR e forja
- Antes de qualquer comando de forja, `git remote get-url origin`: `github.com` usa `gh`; outro host (GitLab corporativo) usa `glab`, e o PR se chama MR. Vale por cima de skill de terceiros que mande usar `gh`. As equivalências estão na skill `forja`.
- Commit termina só com o trailer `Co-Authored-By: Claude <noreply@anthropic.com>`. Corpo de PR/MR termina com "Desenvolvido com apoio do Claude Code." Nunca `Claude-Session:`, link de sessão nem "🤖 Generated with Claude Code". Vale para os briefs de worker.
- PR/MR no padrão de empresa (título em Conventional Commits, seções, veredito, selos e a lista "Mudanças na forja"): skill `review-pr`. O hook `~/.claude/hooks/pr-revisao.sh` nega abrir sem as seções e o veredito, e nega o merge de PR importante sem o rótulo `revisado-por-humano`, que só o responsável põe. O Claude nunca põe esse rótulo nem aprova o próprio MR.

# Sessões
Teto de ~350 mil tokens de contexto por sessão: o hook `auto-handoff.sh` avisa, e aí é handoff e `/clear` (também ao fechar uma tarefa). No máximo 2 sessões de desenvolvimento por projeto (em geral back e UI), mais 1 de ajustes e processo, coordenadas pelo arquivo de estado do projeto, não por mensagem.
