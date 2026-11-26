# Spec 003 do modo noite: sem laço, sem trem e sem parar no meio

Status: aprovada pelo Gomes em 26/11/2026, por modal. Vale por cima da `SPEC.md` e da `SPEC-002-trem-com-pulo.md` nos pontos que toca. Depois de aprovada, o texto entra na `SPEC.md`.

## Pedido literal

"Vamos revisar o modo noite, gastou muito token, acho que da pra cortar algumas coisas ou revisar a pipeline dele. E também fez perguntas durante a noite e "embaralhou" trabalho e demorou pra entregar..."

Decisões por modal em 26/11:
- Branch de tarefa nova: "Da base, salvo dependência".
- Perguntas: "A ideia do noite é rodar sem parar até terminar o que dá, então pergunta só antes, nada no meio. O que faltar vira arquivo de relatório com perguntas e pendencias. Limpa os arquivos velhos também".
- Pendência sem resposta: trava só a tarefa dela.
- Tetos: 90 min, 150 turnos, 3 tentativas, mais um teto de sessões por tarefa em cada noite.

## Problema

Medido nas sessões de 22/11 18h a 23/11 15h do PathWise (logs em `.noite/logs/` e transcrições em `~/.claude/projects/-home-gomes-dev-plataforma-financeiro-noite/`). Custo da noite: cerca de US$ 200.

1. **Laço do `ajustar`.** 97 sessões `ajustar #18` seguidas entre 20h40 e 21h47 de 22/11, todas `bloqueada`, sem commit: cerca de US$ 28 e 65 M tokens. Causa no código: `proxima()` devolve a #18 pelo ramo `publicar_pendente`, `processar()` desvia para `ajustar()` porque `ajuste_pendente` está ligado, o `ajustar` termina `bloqueada` e volta sem pôr a #18 em `tentou_pub`. O contador `cb["sem"]` nunca é alcançado no ramo `bloqueada`.
2. **Pergunta descoberta tarde.** #25 (US$ 38), #37 (US$ 14), #31 (US$ 11) e #68 gastaram horas de worker antes de virar pendência. Das 19 pendências da noite (P46 a P64): 7 vieram do trem (base sem a dependência, conflito de merge), 6 de área sensível fora da lista liberada (`lib/auth`, migration), 5 de lacuna de spec e 1 de teste instável.
3. **Trem segura quem não depende.** A #20 depende de #15, #17 e #22, mas saiu da branch da #18; a #19 não depende da #20, mas saiu dela. Com a #18 parada pela P34, as duas ficaram sem PR mergeável.
4. **Contexto grande na sessão principal.** Toda sessão começa com cerca de 63 mil tokens. O Opus principal fez 2.657 turnos com 122 mil tokens de contexto em média (325 M lidos do cache), porque lê spec com `cat`, faz `git diff` de 27 KB e abre print de até 480 KB no próprio contexto. A SKILL já manda delegar e não foi seguida. Medição de 26/11: sem os servidores MCP, o início da sessão cai de 53,9 mil para 45,2 mil tokens.
5. **Fila e pasta inchadas.** A `docs/noite-fila.json` tem 242 KB, dos quais 225 KB são `respostas`, quase todas as mesmas respostas gerais do preparo de 19/11 copiadas em cada uma das 33 tarefas. A `.noite/` tem 1,8 GB e 130 entradas soltas (handoffs, planos, corpos de PR, prints e 1.025 logs).
6. **Tetos subidos.** A fila do PathWise está com 120 min, 250 turnos e 5 tentativas.

## Regras

**R-01. Uma sessão por tipo e por tarefa em cada volta do laço.** O `noite.py` nunca abre de novo, na mesma noite, uma sessão `ajustar`, `/pr-reviewer` ou `publicar` de uma tarefa que já passou por aquele tipo nesta noite, qualquer que seja o caminho que levou até ela (`ajuste_pendente`, `publicar_pendente` ou retomada). `ajustar` que termina `bloqueada` ou sem commit desliga `ajuste_pendente`; só uma resposta nova a uma pendência da tarefa liga de novo.

**R-02. Teto de sessões por tarefa em cada noite.** Cada tarefa roda no máximo 4 sessões de trabalho (`executar` e `ajustar` somadas) por noite, campo `teto_sessoes_tarefa` da fila, padrão 4. A revisão e o `publicar` rodam no máximo uma vez cada por noite. Ao bater o teto, a tarefa fica como está (sem virar `desistida`), o `noite.md` anota "#N parou no teto de 4 sessões nesta noite" e a noite segue para a próxima.

**R-03. Tetos padrão.** 90 min por sessão, 150 turnos e 3 tentativas. O validador recusa fila com valor acima disso sem o campo `motivo_tetos`.

**R-04. Branch nova sai da base.** Substitui a R-05 da SPEC-002. A branch de uma tarefa nova sai de `origin/<base>`. Só sai de outra branch quando a tarefa tem em `depende_de` (direto) uma tarefa `feita` cuja branch existe e não está em `origin/<base>`: aí a base é a branch dessa dependência, e se houver mais de uma, a da última na ordem da fila, com `git merge --no-edit` das outras. Conflito aborta o merge e vira pendência, como na R-06 da SPEC-002. O PR empilhado (R-11 da SPEC-002) passa a acontecer só nesse caso.

**R-05. Pergunta só antes.** No `/modo-noite preparar`, antes de a tarefa entrar na fila, um `explorer` (Sonnet) lê a issue e os trechos da spec citados nela e devolve, por tarefa:
- decisão que a spec não fecha (texto da tela, código de erro, valor, ordem);
- arquivo de área sensível que a fatia vai tocar e não está liberado (`lib/auth`, migration, papel do banco, `proxy.ts`, CI);
- pacote que a fatia vai instalar e não está em `dependencias`;
- dependência de outra tarefa que a issue não declara.

Cada item vai ao Gomes por modal, uma decisão por pergunta, com a recomendação primeiro. A resposta entra em `respostas` da tarefa (ou em `autorizacoes`, quando libera área ou pacote). Tarefa com item sem resposta não entra na fila.

**R-06. A noite não para no meio.** A sessão da noite nunca espera nem pergunta. Dúvida que aparece mesmo assim vira pendência no `docs/noite.md` e a sessão continua com tudo o que não depende dela. Termina `bloqueada` só quando nada mais da tarefa pode andar sem a resposta. O `noite.py` segue para a próxima tarefa; nenhuma pendência para a noite.

**R-07. Pendência trava só a sua tarefa.** O `noite` não recusa mais a noite por pendência sem resposta. Tarefa com pendência sem resposta, e quem depende dela direta ou indiretamente, não roda; o `noite.md` lista "#N parada pela P<n>". As pendências sem resposta passam para o `noite.md` da noite nova com o mesmo número. Formato ilegível continua recusando a noite inteira (falha fechada).

**R-08. Relatório da noite.** O `docs/noite.md` continua sendo o relatório: tabela de resumo, pendências com o campo `Resposta` e detalhe por tarefa. No fim da noite ele ganha, no topo, a seção `## Para você` com três listas: PRs prontos para merge, pendências novas desta noite e tarefas paradas (por pendência, teto ou dependência), cada item numa linha.

**R-09. Fila enxuta.** As respostas que valem para a fila inteira ficam uma vez só, em `contexto` no topo da fila (lista de `{pergunta, resposta}`). `respostas` de cada tarefa guarda só o que é dela. No começo de cada noite, o `noite.py`:
- move para `contexto` toda resposta que aparece igual (mesma `pendencia`, `pergunta` e `resposta`) em todas as tarefas que a têm, e tira das tarefas;
- tira da fila a tarefa `feita` cuja branch já está em `origin/<base>` e guarda a entrada em `.noite/fila-arquivo.json`.

A sessão da noite lê `contexto` e a entrada da própria tarefa, nada mais da fila.

**R-10. Sessão da noite com menos contexto, por código.**
- Toda sessão aberta pelo `noite.py` roda com `--strict-mcp-config` e uma configuração de MCP vazia.
- Um hook `PreToolUse` da noite, em `noite-settings.json`, nega na sessão principal (chamada sem `agent_id` no payload do hook) a leitura de imagem (`.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`) e a leitura de arquivo acima de 40 KB sem `offset` e `limit`, com a mensagem "à noite, a sessão principal delega leitura grande a um subagente (explorer ou worker)". Subagente não é afetado.
- As sessões rodam com `BASH_MAX_OUTPUT_LENGTH=12000`, para saída longa de comando ir para arquivo com prévia.
- O SKILL.md fica só com `executar`, `ajustar` e `publicar`; o `preparar` vai para `PREPARAR.md`, lido só de dia.

**R-11. Limpeza da `.noite/`.** A partir desta spec, o que a sessão da noite cria fica em `.noite/noites/<noite_id>/` (logs, planos, corpos de PR, prints, saídas), exposta como `NOITE_TMP`. Fora dela ficam só: `lock`, `noite-inicio.json`, `handoff-<N>.md`, `fila-arquivo.json`, os relatórios `noite-<id>.md` e os caches (`pnpm-store`, `cache`, `xdg-cache`). No começo de cada noite, o `noite.py` apaga:
- as pastas de `noites/` além das 3 mais recentes;
- `handoff-<N>.md` de tarefa que saiu da fila ou está `feita`;
- relatórios `noite-<id>.md` e cópias `noite-fila-antes-*` com mais de 14 dias.

Nada fora dessa lista é apagado automaticamente. A limpeza nunca apaga, mesmo velhos: `google-oauth.json` e qualquer outro arquivo `.json` ou `.env*` na raiz da `.noite/`, `pnpm-store/`, `cache/`, `xdg-cache/`, `lock`, `noite-inicio.json` e `fila-arquivo.json`. O teste da R-11 confere esses nomes.

**R-12. Limpeza única do que já existe.** Depois da aprovação, a sessão principal mostra ao Gomes a lista do que sai da `.noite/` do PathWise hoje: logs, handoffs, planos, corpos de PR, prints, `verificar-*`, cópias antigas da fila e a pasta `arquivo/`. Ficam fora da lista os caches e o `google-oauth.json`. Só apaga depois do ok.

## Critérios de aceite

- **C1 (R-01).** Dado a #18 `feita` com `ajuste_pendente` e `publicar_pendente` ligados e a falsa do `ajustar` devolvendo `bloqueada` sem commit, quando a noite roda, então abre exatamente 1 sessão `ajustar #18`, nenhuma `publicar #18`, e a #18 termina com `ajuste_pendente: false`.
- **C2 (R-01).** Dado o cenário de C1 e, na noite seguinte, uma resposta nova a uma pendência da #18, então a #18 volta a ter `ajuste_pendente: true` e roda 1 sessão `ajustar`.
- **C3 (R-02).** Dado a #25 com a falsa do `executar` devolvendo sempre `continuar` com mudança de arquivo, quando a noite roda, então abre 4 sessões `executar #25`, a #25 continua `pendente` e o `noite.md` tem "#25 parou no teto de 4 sessões nesta noite"; a tarefa seguinte da fila roda depois.
- **C4 (R-03).** Dado `teto_sessao_min: 120` sem `motivo_tetos`, quando o `noite` valida, então recusa com "teto_sessao_min 120 acima do padrão 90: explique em motivo_tetos".
- **C5 (R-04).** Dado #18 `feita` sem merge e #20 pendente com `depende_de: [15, 17, 22]`, todas mergeadas menos a #18, quando a #20 começa, então a branch da #20 sai de `origin/staging` e o PR dela tem base `staging`.
- **C6 (R-04).** Dado #22 `feita` sem merge e #20 com `depende_de: [22]`, quando a #20 começa, então a branch sai da branch da #22 e o PR é empilhado sobre o da #22.
- **C7 (R-04).** Dado #17 e #22 `feitas`, as duas sem merge, a #22 depois da #17 na fila e a #20 com `depende_de: [17, 22]`, quando a #20 começa, então a branch sai da branch da #22 e recebe `git merge --no-edit` da #17; com conflito, o merge é abortado e a #20 fica `bloqueada` com pendência que cita a #17.
- **C8 (R-06, R-07).** Dado a P50 da #37 sem resposta e a #23 com `depende_de: [37]`, quando o Gomes roda `noite`, então a noite começa, a #37 e a #23 não rodam, o `noite.md` novo lista "#37 parada pela P50" e "#23 parada pela P50" e mantém a P50 com o mesmo número e o campo vazio; as outras tarefas rodam.
- **C9 (R-07).** Dado um `noite.md` com uma pendência sem o `---` de fechamento, quando o Gomes roda `noite`, então recusa como hoje.
- **C10 (R-08).** Dado uma noite que termina com o PR da #22 pronto, a P65 nova e a #37 parada pela P50, então o `noite.md` começa com `## Para você` e as três listas, cada uma com esse item.
- **C11 (R-09).** Dado a fila do PathWise de 23/11 (cópia em fixture), quando a noite começa, então as respostas `preparar-19-11-noite` iguais saem das tarefas e ficam uma vez em `contexto`, as tarefas `feita` com branch em `origin/staging` vão para `fila-arquivo.json`, e o arquivo da fila fica abaixo de 60 KB.
- **C12 (R-10).** Dado o `argv` montado pelo `noite.py` para qualquer sessão, então ele contém `--strict-mcp-config` e `--mcp-config` com um arquivo `{"mcpServers":{}}`, e o ambiente tem `BASH_MAX_OUTPUT_LENGTH=12000`.
- **C13 (R-10).** Dado o hook com o payload de um `Read` de `print.png` sem `agent_id`, então nega com a mensagem da R-10; com `agent_id`, deixa passar; com `Read` de um arquivo de 50 KB sem `limit`, sem `agent_id`, nega; com `limit: 200`, deixa passar.
- **C14 (R-11).** Dado `.noite/noites/` com 5 pastas, `handoff-11.md` de tarefa `feita`, `handoff-25.md` de tarefa pendente e um `noite-20261101-0000.md` de 25 dias, quando a noite começa, então sobram as 3 pastas mais novas, o `handoff-25.md`, os caches e qualquer arquivo fora da lista da R-11; os outros somem.
- **C15.** A suíte atual da skill continua verde, salvo as 2 falhas antigas de `test_hooks` (hash do hook `time-de-agentes`), que esta spec manda atualizar depois de conferir o hook.
- **C16 (R-05).** Depois desta spec, o `PREPARAR.md` tem o passo da R-05, com o brief do `explorer` e o formato das perguntas. Conferência de leitura pelo Gomes; não há teste automático.

## Testes de aceite

Em `testes/`, com o `claude` e o `gh` falsos e repositórios git temporários, um teste por critério, com o ID no nome (`test_003_c1_ajustar_nao_repete`):
- T1 a T3 reproduzem C1 a C3 contando as chamadas registradas pelo `claude` falso.
- T4 chama o validador.
- T5 a T7 conferem a base com `git merge-base --is-ancestor` e o `--base` passado ao `gh` falso.
- T8 e T9 chamam o lançador e conferem o código de saída e o `noite.md`.
- T10 confere o topo do `noite.md` depois de uma noite falsa.
- T11 usa a fila de 23/11 como fixture, sem dado sensível (só a estrutura e as respostas gerais).
- T12 confere o `argv` e o ambiente gravados pelo `claude` falso.
- T13 chama o hook com payloads JSON fixos. Antes de escrever, o `worker` confere numa sessão real que o payload do `PreToolUse` traz `agent_id` em chamada de subagente; se não trouxer, para e avisa.
- T14 monta a `.noite/` falsa e confere o que sobra.

## Fora do escopo

- Trocar o modelo da sessão principal da noite (continua Opus, regra global).
- Rodar o `verificar` com e2e uma vez só por tarefa.
- Mexer nos PRs abertos #94 (#20, base `noite/18`) e #87 (#19, base `noite/20`): é trabalho de dia.
- Reescrever a fila do PathWise além do que a R-09 faz sozinha; o próximo `/modo-noite preparar` cuida do resto.
- Execução em paralelo.

## Perguntas respondidas (26/11)

1. Teto de sessões (R-02): 4 sessões de trabalho (`executar` e `ajustar` somadas), mais no máximo 1 revisão e 1 `publicar` por tarefa em cada noite.
2. Limpeza (R-11): guardar as 3 noites mais recentes em `noites/` e 14 dias de relatórios e cópias da fila.
