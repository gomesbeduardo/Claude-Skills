# Spec 005 do modo noite: vault do Obsidian, modo um por um e teste de aceite protegido

Status: rascunho de 07/12/2026, esperando a aprovação do Gomes. Vale por cima da `SPEC.md` e das specs 002 a 004 nos pontos que toca.

## Pedido literal

"Fica de olho, acho que o paperclip não vai funcionar... Quais outros harness podemos usar? E quero usar obsidian como cérebro. Segue mais além e pesquisa mais sobre o que as pessoas usam para coordenar filas e agentes de forma mais autonoma e matém qualidade aumentando a escala principalmente em trabalhos já pré-definidos e com specs e afins aprovados."

"Pode encerrar o paperclip e tira ele fora."

Decisões por modal em 07/12:
- Executor no lugar do Paperclip: o modo noite, com cada tarefa num processo `claude -p` novo.
- Obsidian: "Vault e algum meio de ter uma UI com grafos e afins, quero ter algo visual e que eu possa ver como/onde está sendo gravado."
- Vault em `~/vault-pathwise`, novo.
- Ordem: esta spec primeiro; a fila da reorganização de PRs e branches (`plataforma_financeiro/.trabalho/fila-reorganizacao-2026-12-07.json`) é o primeiro teste.
- Pedido anterior, que vale para essa fila: "ir perguntando um por um, até fechar".

Pesquisa que embasa: `/home/gomes/dev/time-de-agentes-evolucao/PESQUISA-HARNESS-2026-12-07.md`.

## Problema

1. O Paperclip foi encerrado. Ele dava um painel para acompanhar e responder, e o modo noite não tem nada visual: o estado fica em `docs/noite-fila.json`, `docs/noite.md` e `.noite/`, arquivos que o Gomes não abre.
2. O modo noite só pergunta por pendência escrita no `docs/noite.md` e segue. Não tem o fluxo "pergunta, espera a resposta, executa, próxima pergunta" que a fila da reorganização pede, onde nada roda sem o ok.
3. Toda tarefa da fila precisa de `issue`. A fila da reorganização tem tarefas sem issue (L1a, CI182, D1 e outras).
4. Nada impede o worker de editar um teste de aceite que já existe para fazer o `verificar` passar. A pesquisa achou relatos de modelos que fazem isso (METR, 06/2025; artigo EvilGenie, 11/2025; os dois vistos só por resultado de busca).

## Regras

**Vault**
- **R-01.** O vault é a pasta `~/vault-pathwise`, com um repositório git local próprio (sem remoto nesta spec). Pastas: `fila/`, `perguntas/`, `handoffs/`, `diario/`, `licoes/`, `decisoes/` e `_painel/`. Uma nota `Comece aqui.md` explica cada pasta em uma linha.
- **R-02.** A fila JSON continua sendo a fonte do orquestrador. A cada mudança de estado de uma tarefa, o `noite.py` grava o espelho dela em `fila/<id>-<slug>.md`. O cabeçalho (frontmatter) traz `id`, `titulo`, `status`, `risco`, `spec`, `branch`, `pr`, `tentativas` e `atualizado`. O corpo traz links para a spec, a pergunta aberta e os handoffs da tarefa.
- **R-03.** Só o `noite.py` escreve o cabeçalho das notas de `fila/`. A sessão do agente nunca edita nota de `fila/`; ela só grava o handoff em `handoffs/<id>-<AAAA-MM-DD-HHMM>.md`, com link para a nota da tarefa.
- **R-04.** Toda escrita do `noite.py` no vault ou no repo acrescenta uma linha em `diario/<AAAA-MM-DD>.md`: hora, tarefa (link), arquivo gravado (link quando estiver no vault, caminho quando estiver no repo) e o que mudou em uma frase. É assim que o Gomes vê onde e quando cada coisa foi gravada.
- **R-05.** Specs e ADRs ficam no repo. O vault tem a pasta `repo-docs`, um link simbólico para `plataforma_financeiro/docs`, para que as specs apareçam no grafo e nos links. Nenhum agente escreve por esse caminho.

**Visual**
- **R-06.** O Obsidian para desktop é instalado no Linux (forma de instalar na P1). O grafo nativo mostra as ligações entre tarefa, spec, pergunta e handoff. `_painel/fila.base` mostra a fila como quadro, agrupada por `status`. `_painel/perguntas.base` lista as perguntas sem resposta.

**Um por um**
- **R-07.** A fila ganha o campo `um_por_um` (padrão `false`). Com `true`, o orquestrador processa as tarefas em ordem e mantém no máximo uma pergunta aberta na fila inteira.
- **R-08.** A tarefa ganha o campo `aprovar_antes` (padrão `false`). Com `true`, antes de abrir a sessão o orquestrador grava `perguntas/<id>.md`, com o que vai ser feito, a recomendação, um exemplo concreto e o campo `resposta:` vazio no cabeçalho. A tarefa só roda depois de `resposta: sim`.
- **R-09.** Resposta `não` ou `ainda não` deixa a tarefa `bloqueada`, com a resposta anotada, e o orquestrador passa para a próxima. Qualquer outro texto vale como orientação: entra no brief da sessão, e a tarefa roda.
- **R-10.** Para esperar a resposta, o comando `noite --um-por-um` confere a pasta `perguntas/` a cada 2 minutos, dentro do `teto_noite_horas`. Ao chegar no teto, encerra e anota no diário onde parou. Nessa espera não roda nenhum processo `claude`.
- **R-11.** As pendências que hoje vão para o `docs/noite.md` passam a ser notas em `perguntas/`, no mesmo formato da R-08. Se o `noite.md` some ou continua é a P2.

**Tarefa sem issue**
- **R-12.** A tarefa pode ter `id` (texto `^[A-Za-z0-9-]{1,20}$`) no lugar de `issue`. Uma das duas chaves é obrigatória, e o `id` é único na fila. O `verificar` continua obrigatório: em tarefa sem código, ele confere o resultado (exemplo: `test -f .trabalho/resgate-2026-12-07/012-apelido-da-conta.md`).

**Teste de aceite protegido**
- **R-13.** Depois da sessão e antes de aceitar "pronto", o orquestrador lista os arquivos de teste modificados ou apagados na branch da tarefa (`git diff --diff-filter=MD` contra a base). Se algum deles já existia na base e contém um ID de teste de aceite da spec da tarefa (padrão `NNN T<n>`), a tarefa fica `bloqueada`, com uma pergunta, salvo `pode_mudar_teste: true` na tarefa. Teste novo, criado pela tarefa, não conta.

**Paperclip fora**
- **R-14.** Saem da `SKILL.md` do modo noite as menções ao modo `paperclip`. O parágrafo "Exceção (01/12): o Paperclip" do `~/.claude/CLAUDE.md` é retirado pelo Gomes: o sandbox não deixa a sessão editar esse arquivo.

## Critérios (Given/When/Then)

- **C-01 (R-02, R-03).** Dado a tarefa `CI182` pendente, quando o `noite.py` a marca como `feita`, então `fila/CI182-*.md` tem `status: feita` e o PR no cabeçalho, e nenhuma sessão de agente gravou nesse arquivo.
- **C-02 (R-04).** Dado qualquer escrita do orquestrador, então o diário do dia tem uma linha nova com hora, tarefa e arquivo.
- **C-03 (R-07, R-08).** Dado `um_por_um: true` e as tarefas L1a e L1b com `aprovar_antes: true`, quando o `noite --um-por-um` começa, então existe só `perguntas/L1a.md` e nenhum processo `claude` foi aberto.
- **C-04 (R-08).** Dado `perguntas/L1a.md` com `resposta: sim`, quando o orquestrador confere, então abre a sessão da L1a e, só depois de ela terminar (feita ou bloqueada), grava `perguntas/L1b.md`.
- **C-05 (R-09).** Dado `resposta: ainda não` na L1b, então a L1b fica `bloqueada` com a resposta anotada e a pergunta da tarefa seguinte é gravada.
- **C-06 (R-12).** Dado uma tarefa com `id: D1` e sem `issue`, quando a fila é validada, então ela passa; dado duas tarefas com `id: D1`, a validação recusa a fila.
- **C-07 (R-13).** Dado um teste da base com `013 T7` no nome e uma tarefa da spec 013 que o altera, quando a sessão termina com "pronto", então a tarefa fica `bloqueada` com uma pergunta e não abre PR.
- **C-08 (R-06).** Dado o vault aberto no Obsidian, quando o Gomes abre o grafo, então vê a nota da tarefa ligada à spec dela em `repo-docs` e aos handoffs.

## Testes de aceite

Em `~/.claude/skills/modo-noite/testes/test_005.py`, com o padrão dos testes que já existem (repo e vault temporários, `claude` falso de `testes/falsos`):
- T1 (C-01), T2 (C-02), T3 (C-03), T4 (C-04), T5 (C-05), T6 (C-06) e T7 (C-07): automáticos, com o nome `005 T<n>`.
- T8 (C-08): conferência visual pelo Gomes, com um print do grafo. Não é automático, e fica como não verificado até ele olhar.

## Fora do escopo

- Paralelo de dia com `claude --bg` e tarefas na nuvem: ficam para uma spec depois de uma semana de medição.
- Servidor MCP para o Obsidian, basic-memory e busca semântica.
- Remoto do git do vault (P3).
- Mudar o `preparar` além de aceitar `id`, `um_por_um`, `aprovar_antes` e `pode_mudar_teste`.
- Métricas de PR (tempo até o merge, retrabalho): vão para a skill `medir-tokens` noutra spec.

## Perguntas abertas

- **P1. Como instalar o Obsidian?** Recomendo o AppImage oficial em `~/Applicativos`, sem root e sem mexer em pacote do sistema. A outra opção é o Flatpak. Instalar programa é área sensível (dependência) e precisa do seu ok.
- **P2. O `docs/noite.md` continua?** Recomendo aposentar: as perguntas passam a morar só em `perguntas/` do vault, e o `noite.py` deixa de ler o `noite.md`. A outra opção é aceitar os dois durante uma semana.
- **P3. O vault ganha um remoto privado no GitHub agora?** Recomendo depois, quando o formato assentar.
- **P4. Quem implementa?** O código mora em `~/.claude/skills/modo-noite/`, que o sandbox não deixa gravar. Recomendo o `worker` com o sandbox desligado só nesta tarefa, com o seu ok para o caso. A outra opção é você liberar a pasta no `/sandbox`.
