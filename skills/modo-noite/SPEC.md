# Spec: modo noite (skill global `modo-noite`)

Aprovada pelo Gomes em 18/11/2026. Spec de processo, escrita pela sessão principal. Mudança de comportamento nesta spec precisa de nova aprovação.

## Pedido literal

> Vamos configurar um "modo noite" ou "autonomo" [...]. A ideia é te dar a liberdade de rodar até concluir o que precisar ser feito sem eu ter que ficar em cima cuidando ou respondendo. Nesses casos, anote o que precisa de mim e siga. Quando eu retornar eu te respondo e tu segue novamente. [...] deve ser uma skill global.

> Se eu rodar o noite, mesmo tendo respostas pendentes da ultima noite, bloqueia e me avisa. Não posso rodar o noite sem resolver o da noite passada. Evita perder trabalho e desorganizar toda a fila e backlog.

Decisões do Gomes em 18/11, tomadas por modal:
- Meio-termo entre sessão única e orquestrador por fase. Uma sessão só "consome demais e causa alucinação", então a noite é um script com watchdog que abre sessão nova.
- Cada sessão compacta no máximo 2 vezes; depois, handoff e sessão nova.
- As respostas do Gomes vão num `.md` que o próximo agente lê: `docs/noite.md`, fora do git, recriado a cada noite.
- A fila é um JSON que aponta para issues do GitHub; a skill `to-issues` passa a poder ser chamada pelo modelo.
- Push e PR: autorizados por noite, na fila. Merge, nunca.
- O watchdog é o systemd do usuário. A noite começa quando o Gomes roda `noite` ao sair.
- Git: uma worktree da noite e uma branch por tarefa.
- O Fable pode ser usado como advisor.
- Com pendência sem resposta da noite anterior, o `noite` recusa.

## Problema

Hoje uma tarefa longa para em quatro situações:
- quando o Claude precisa de confirmação ou de uma decisão;
- quando o contexto passa de 350 mil tokens, porque o hook `auto-handoff.sh` manda pedir `/clear`;
- quando bate o limite de uso;
- quando a sessão declara pronto sem estar.

O artigo de referência ("Running Claude Code autonomously overnight", evekhm) resolveu o contexto com uma sessão `claude --print` nova por fase, o `STATUS.md` e saída de comando redirecionada para log. Ele não trata decisão humana: pula todas as confirmações. Nenhum orquestrador aberto pesquisado faz "anota a pergunta, pula para a próxima e retoma depois da resposta".

## Peças

Tudo mora em `~/.claude/skills/modo-noite/`:

| Arquivo | Papel |
|---|---|
| `SKILL.md` | Três modos: `preparar` (de dia, com o Gomes), `executar #N` e `publicar #N` (dentro das sessões da noite). |
| `SPEC.md` | Esta spec. |
| `noite.py` | Orquestrador (Python 3.10, só biblioteca padrão): lê a fila, abre uma sessão por tarefa, verifica, escreve o relatório. |
| `noite` | Lançador em bash que o Gomes roda (link em `~/.local/bin/noite`): confere as travas e abre o `noite.py` com `systemd-run --user`, com `Restart=on-failure` e `RuntimeMaxSec`, e o `systemd-inhibit` dentro da unidade para a máquina não dormir. |
| `noite-settings.json` | Passado com `--settings` só nas sessões da noite: `permissions.denyInsteadOfPrompting: true` e os hooks da noite. O `settings.json` global não muda. |
| `hooks/` | `compactacao.py` (PreCompact: conta por sessão e bloqueia a 3ª), `retoma.py` (SessionStart `compact`, reinjeta tarefa e regras), `saida.py` (Stop, só libera com status e, se for `continuar`, com handoff). O contador fica no PreCompact porque a documentação não diz se o PostCompact roda antes ou depois do SessionStart. |
| `testes/` | Testes `unittest` do orquestrador (com um `claude` e um `gh` falsos no `PATH`) e dos hooks (com JSON de entrada fixo). |

No projeto, todos fora do git pelo `.git/info/exclude`, sem commit:
- `docs/noite.md`: relatório e pendências, para o Gomes.
- `docs/noite-fila.json`: a fila.
- `.noite/`: handoffs por tarefa, logs `stream-json`, lock, contadores.

A worktree da noite fica em `../<projeto>-noite`.

## Fila (`docs/noite-fila.json`)

```json
{
  "projeto": "plataforma_financeiro",
  "repo": "gomesbeduardo/plataforma_financeiro",
  "base": "staging",
  "preparada_em": "2026-11-18T22:40-03:00",
  "noite_atual": null,
  "teto_noite_horas": 9,
  "teto_sessao_min": 90,
  "teto_turnos": 150,
  "tentativas_max": 3,
  "autorizacoes": {
    "push_branch": true,
    "abrir_pr": true,
    "dependencias": ["vitest"],
    "areas_sensiveis": [],
    "advisor_fable": true
  },
  "tarefas": [
    {
      "issue": 11,
      "titulo": "Cadastro de contas",
      "spec": "docs/specs/001-contas.md",
      "risco": "alto",
      "verificar": "pnpm --filter motor test",
      "depende_de": [],
      "status": "pendente",
      "tentativas": 0,
      "branch": null,
      "pr": null,
      "respostas": []
    }
  ]
}
```

- `status` é `pendente`, `feita`, `bloqueada` ou `desistida`, e só o `noite.py` muda esse campo.
- `risco` é `alto` (regra de negócio, cálculo, dado, área sensível) ou `comum`, e decide se a revisão final usa o Fable ou o Opus.
- A sessão nunca edita a fila; ela informa o resultado num bloco de status, no fim da última mensagem.
- Os critérios de aceite moram na issue; a fila guarda só o que o script precisa.

## Fluxo

### `/modo-noite preparar` (de dia, sessão normal)

1. Lê as issues abertas e o `docs/noite.md` anterior, se houver. Se ele ainda tem pendência sem resposta, a sessão para por aí: mostra as pendências e resolve uma por vez com o Gomes, por modal, antes de montar a fila nova.
2. Monta a fila com o Gomes por modal. A sessão:
   - pergunta quais issues entram;
   - confere se cada uma tem spec aprovada e critérios na issue;
   - fecha o comando `verificar` de cada tarefa;
   - pede as autorizações da noite.

   Plano sem issue passa antes pela `to-issues`.
3. Recusa tarefa sem spec aprovada (exceto doc e rascunho de spec), sem `verificar` ou com pergunta aberta conhecida. Cada recusa é dita ao Gomes com o motivo.
4. Grava `docs/noite-fila.json`, mostra o resumo e lembra: "rode `noite` no terminal do projeto".

### `noite` (o Gomes roda ao sair)

1. **Trava da noite anterior.** Se o `docs/noite.md` tem alguma pendência com `Resposta:` vazio, o `noite` recusa e não abre nada. Ele lista as pendências em aberto (número, issue e pergunta) e diz: "responda no docs/noite.md e rode de novo". Não há opção para forçar.
2. Confere:
   - o lock;
   - a fila válida;
   - se o `claude` existe;
   - se a versão do Claude é pelo menos 2.1.319.
3. Abre o `noite.py` no systemd do usuário e devolve o terminal, com o nome da unidade e como acompanhar (`journalctl --user -u claude-noite-<projeto> -f`).
4. **Sempre abre o `noite ver`** numa aba nova do terminal (`gnome-terminal --tab`), sem opção para desligar (pedido do Gomes em 18/11: "não gosto de deixar algo rodando sem eu poder ver"). Sem terminal gráfico disponível, diz como abrir à mão.

### `noite ver` (acompanhamento ao vivo)

- Mostra a sessão em andamento de forma legível: hora, tipo de sessão (`executar`, `revisao`, `publicar`) e issue, cada ferramenta chamada com um resumo curto da entrada, o texto do Claude (cortado), as compactações, as recusas de permissão e o resultado final com o `NOITE_STATUS`.
- Quando o orquestrador abre uma sessão nova, troca para ela sozinho, com um cabeçalho que separa as duas.
- Pode ser fechado e aberto de novo a qualquer hora (`noite ver` no repositório) sem afetar a noite; ao abrir, mostra o fim da sessão atual e segue ao vivo.
- Quando a noite termina, mostra o resumo do `docs/noite.md` e para.
- Só lê arquivos; nunca escreve nada nem mexe nos processos da noite.
- De manhã, qualquer sessão também abre interativa com `claude --resume <session-id>`; o `noite ver` mostra o id no cabeçalho de cada sessão.

### `noite.py`

1. **Retomada.** Por causa da trava do `noite`, toda pendência chega aqui respondida. O script:
   - copia cada resposta para `respostas` da tarefa;
   - devolve a tarefa a `pendente`. Se a resposta for "tirar da fila", a tarefa sai da fila; se for "tentar de novo", uma tarefa `desistida` tem as tentativas zeradas;
   - guarda o `noite.md` anterior em `.noite/noite-<id>.md` e começa um `docs/noite.md` novo. Nada é apagado.

   Se ainda achar pendência sem resposta, ou título de pendência fora do formato, ou `Resposta:` fora de uma pendência, o script para sem rodar nada, como reserva da trava. A leitura falha fechada: na dúvida, recusa e diz a linha.

   Toda pendência respondida devolve a tarefa a `pendente`, mesmo que ela estivesse `feita`. Se a pendência veio da sessão `publicar`, a tarefa fica `feita` com `publicar_pendente: true` e, na noite seguinte, só a revisão e a publicação rodam de novo.
2. `git fetch` e criação ou atualização da worktree da noite.
3. Para cada tarefa `pendente` cujas dependências estão `feita`, em ordem:
   1. Cria a branch `noite/<issue>-<slug>` a partir de `origin/<base>`. Se a tarefa depende de outra feita nesta noite, sai da branch dela, e isso é anotado.
   2. Roda a sessão:
      ```
      timeout <teto_sessao> claude -p "/modo-noite executar #<issue>" \
        --session-id <uuid> -n noite-<issue> \
        --permission-mode auto --permission-prompts none \
        --settings ~/.claude/skills/modo-noite/noite-settings.json \
        --advisor fable --output-format stream-json --verbose \
        --max-turns <N> < /dev/null > .noite/logs/<issue>-<n>.jsonl
      ```
      O ambiente da sessão leva:
      - `CLAUDE_NOITE=1`;
      - `CLAUDE_CODE_RETRY_WATCHDOG=1`, com teto de espera de 6 h;
      - `BASH_DEFAULT_TIMEOUT_MS` e `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`, que dão 30 min a servidor e e2e.

      Sem `--advisor fable` quando `advisor_fable` é falso.
   3. Lê a última linha `result` do log e o bloco de status:
      - `pronto`: roda `verificar` na worktree. Com saída 0, a tarefa fica `feita`; se não, conta uma tentativa com o erro.
      - `continuar`: houve handoff por compactação; abre sessão nova para a mesma tarefa, que lê `.noite/handoff-<issue>.md`.
      - `bloqueada`: confere se há pendência dela no `noite.md`. Se não houver, escreve uma genérica com o fim do log.
      - Sem status, erro, `timeout` (exit 124) ou `error_max_turns`: conta uma tentativa.
   4. Circuit breaker: 3 sessões sem mudar arquivo ou o mesmo erro 5 vezes deixam a tarefa `desistida`. O diagnóstico vira uma pendência no `noite.md`, com `Resposta:` para "tentar de novo", "tirar da fila" ou uma orientação. Como toda pendência, ela trava a noite seguinte até ser respondida.
   5. Com `feita`: push e PR só se autorizados. O PR passa antes por uma sessão nova `claude -p "/pr-reviewer <branch>"`, que é a revisão independente: Fable em alto risco, Opus no PR comum. Depois vem a sessão `/modo-noite publicar #<issue>`, que segue a `review-pr`.
      - Achado crítico, alto ou médio é corrigido nessa sessão pelo `worker`, com um teste por achado, e não ganha nova rodada de revisão.
      - Achado baixo vira recomendação no corpo do PR.
4. Limite semanal (reset além de 6 h), 20 recusas numa sessão ou o teto da noite estourado: o script para, escreve o motivo e encerra.
5. No fim:
   - escreve o topo do `noite.md`;
   - confere que nada iniciado pela noite ficou rodando;
   - remove o lock;
   - manda a notificação do desktop (`notify-send` ou, sem ele, `gdbus`).

### `/modo-noite executar #N` (dentro de cada sessão)

1. **Orientação, sempre nesta ordem.** Lê a issue, a spec, `respostas` da fila, `.noite/handoff-<N>.md` (se houver), a seção da tarefa no `noite.md` e `git log -20`. Depois roda os testes que já passavam.
2. Trabalha pela `time-de-agentes`:
   - código só pelo `worker`, com TDD;
   - pesquisa pelo `researcher`;
   - o Fable como advisor, quando autorizado.

   Comandos com saída longa vão para `.noite/logs/` e só o `tail -20` entra na conversa. Não relê arquivo grande e não recapitula.
3. **Decisão do Gomes ou ação recusada.** A sessão:
   - acrescenta ao `noite.md`, na seção `Pendências`, uma entrada numerada com a issue, a pergunta, um exemplo concreto, a recomendação, o que fica parado e o campo `Resposta:` vazio;
   - não tenta a mesma ação de outro jeito;
   - se o resto da tarefa não depende disso, segue; se depende, termina com `bloqueada`.
4. Nunca:
   - presume regra de negócio;
   - faz merge;
   - põe o rótulo `revisado-por-humano`;
   - mexe em área sensível fora de `areas_sensiveis`;
   - instala dependência fora de `dependencias`;
   - edita a fila.
5. Commit a cada marco, na branch da tarefa.
6. Fecha com o bloco
   ```
   NOITE_STATUS: pronto | continuar | bloqueada
   NOITE_RESUMO: <uma linha>
   ```
   Antes de `pronto`, roda o `verificar` e confere os critérios da issue. Antes de `continuar`, escreve o handoff.

### Contexto e compactação

- `compactacao.py` (PreCompact) soma 1 em `.noite/compactacoes/<session_id>` e, como reserva, bloqueia a 3ª compactação.
- `retoma.py` (SessionStart `compact`) reinjeta a tarefa, as regras da noite e o caminho do handoff. Na 2ª compactação acrescenta: "escreva `.noite/handoff-<N>.md` e termine com `NOITE_STATUS: continuar`".
- `saida.py` (Stop):
  - bloqueia a saída sem bloco de status, até 3 vezes;
  - bloqueia `continuar` sem handoff escrito;
  - fora isso, libera.
- O `auto-handoff.sh` e o `time-de-agentes.sh` ficam quietos quando `CLAUDE_NOITE=1`, para não pedir `/clear` aos 350 mil tokens. No modo noite, o `time-de-agentes.sh` troca o lembrete do grilling por modal pelo de pendência.

### `docs/noite.md`

```markdown
# Noite de 18/11/2026
<!-- noite-id: 20261118-2302 -->

Início 23:02, fim 06:41. Parou por: fila concluída.

## Resumo
| Issue | Status | Branch | PR | Prova |
|---|---|---|---|---|
| #11 | feita | noite/11-contas | #31 | `pnpm --filter motor test`: 42 passed |

## Pendências (responda no campo Resposta)
### P1 · #12 · Saldo inicial de conta conjunta
Pergunta: ...
Exemplo: ...
Recomendação: ...
Parado: ...

**Resposta:** 

---

## Detalhe por tarefa
...
```

Formato que o script lê: cada pendência começa em `### P<n> · #<issue> · <título>`. O campo de resposta fica destacado (pedido do Gomes em 18/11): linha em branco antes, `**Resposta:**`, linha em branco depois e `---` fechando a pendência. A resposta é o texto depois de `**Resposta:**` (ou do antigo `Resposta:`) até a linha `---`, um campo ou um título. Se só houver espaço em branco, a pendência está em aberto.

## Critérios de aceite

- **C1. Nada fica esperando.** Dado uma sessão da noite que tenta uma ação que pediria confirmação, quando a ação é recusada, então a sessão não fica parada esperando, a recusa aparece em `permission_denials` do log e, se a ação era necessária, o `noite.md` ganha uma pendência.
- **C2. Pergunta vira pendência.** Dado uma tarefa que precisa de decisão do Gomes, quando a sessão chega nela, então o `noite.md` ganha uma pendência com pergunta, exemplo, recomendação e `Resposta:` vazio, a tarefa fica `bloqueada` e o script passa para a próxima tarefa.
- **C3. Pronto verificado.** Dado uma sessão que termina com `NOITE_STATUS: pronto`, quando o `verificar` falha, então a tarefa não fica `feita` e conta uma tentativa.
- **C4. Duas compactações.** Dado uma sessão que compacta pela 2ª vez, quando ela termina, então existe `.noite/handoff-<N>.md`, o status é `continuar` e a próxima sessão da mesma tarefa começa lendo o handoff.
- **C5. Retomada.** Dado uma tarefa `bloqueada` com `Resposta:` preenchida no `noite.md`, quando o Gomes roda `noite` de novo, então a tarefa volta a `pendente` com a resposta em `respostas`, e o `noite.md` novo não traz mais aquela pendência.
- **C6. Limites.** Dado o limite semanal atingido, quando o reset passa de 6 h, então o script encerra com o motivo no `noite.md`. Dado o limite de 5 h, a sessão espera o reset e segue.
- **C7. Limpeza.** Dado o fim da noite, quando o script termina, então não há processo da noite no `ps`, o lock foi removido e chegou uma notificação.
- **C8. Travas.** Dado `abrir_pr: false`, nenhum PR é aberto. Em nenhum caso há merge ou rótulo `revisado-por-humano`.
- **C9. Uma noite por vez.** Dado um lock ativo, quando o Gomes roda `noite` de novo, então o comando recusa e mostra a noite em curso.
- **C10. Trava de pendência.** Dado um `noite.md` com ao menos uma pendência com `Resposta:` vazio, quando o Gomes roda `noite`, então nada é aberto (nem worktree, nem lock, nem sessão), a fila fica intacta e o terminal lista as pendências em aberto.

## Testes de aceite

Num repositório de rascunho (`~/dev/teste-noite`, com remoto falso, sem push), com 3 issues simuladas por um arquivo local:
1. A tarefa A soma dois números com teste, e o `verificar` é `node --test`. Esperado: `feita`.
2. A tarefa B depende de uma regra não definida ("arredondar para cima ou para baixo?"). Esperado: `bloqueada` e pendência P1 no `noite.md`.
3. A tarefa C gera saída grande o bastante para forçar compactação, com `--autocompact` baixo no teste. Esperado: 2 sessões, handoff escrito, `feita`.
4. Depois disso, `pgrep -f "claude -p"` não acha nada da noite, o lock sumiu e houve notificação.
5. Rodar `noite` sem responder P1. Esperado: recusa listando P1; `git worktree list`, a fila e o lock ficam como estavam (C10).
6. Responder P1 com "para cima" e rodar `noite` de novo. Esperado: B `feita`, e o `noite.md` novo sem P1.
7. Rodar `noite` duas vezes seguidas. Esperado: a segunda recusa (C9).

Os testes dos hooks (contador, Stop e PreCompact) rodam com o JSON de entrada fixo, sem chamar o Claude. Os do orquestrador rodam com `claude` e `gh` falsos no `PATH`.

## Fora do escopo

- Rotina na nuvem e disparo por horário.
- Notificação no celular. A primeira versão manda só a do desktop, porque a do celular depende do Remote Control, que não vale em `-p`.
- Rodar duas tarefas em paralelo.
- Merge, aprovação e o rótulo `revisado-por-humano`.
- GitLab: a fila aponta para issues do GitHub nesta versão. O `glab` fica para depois.

## Riscos

- O `noite.py` roda `claude -p` com o modo `auto`. O classificador do modo `auto` e os hooks atuais (`pr-revisao`, `recursos`, `time-de-agentes-edicao`) continuam valendo e são a proteção principal.
- Os `.claude/settings*.json` do projeto podem ter regras que a sessão de planejamento não conseguiu ler (estavam mascarados pelo sandbox), e elas também rodam à noite.
- Gasto: cada sessão conta para o limite do plano, e o advisor e a revisão no Fable contam para o limite semanal dele.
- O `~/.claude` é versionado e o hook `versiona-claude.sh` faz push sozinho. A skill vai para o remoto na primeira parada de sessão depois de criada.

## Perguntas respondidas (18/11)

1. **Revisão à noite.** Tarefa de alto risco também recebe a revisão final à noite. A sessão `/pr-reviewer` chama o `code-reviewer` no Fable e, se aprovar, abre o PR. Isso consome o limite semanal do Fable. PR comum usa o Opus.
2. **Tetos.** Por sessão, 90 min e 150 turnos. Por tarefa, 3 tentativas. Por noite, 9 h. Todos ajustáveis na fila (`teto_sessao_min`, `teto_turnos`, `tentativas_max`, `teto_noite_horas`).
3. **CLAUDE.md global.** Ganha uma linha: no modo noite, as autorizações da fila valem como o pedido do responsável para push e PR (sem merge), e o limite de 2 compactações por sessão substitui o handoff aos 350 mil.

## Contrato de implementação

Detalhes que os workers seguem. Não mudam comportamento; ficam aqui para os dois lados (script e hooks) falarem a mesma língua.

**Variáveis que o `noite.py` passa a cada sessão:**

| Variável | Valor |
|---|---|
| `CLAUDE_NOITE` | `1` |
| `NOITE_REPO` | caminho absoluto do repositório principal |
| `NOITE_DIR` | `<NOITE_REPO>/.noite` |
| `NOITE_MD` | `<NOITE_REPO>/docs/noite.md` |
| `NOITE_FILA` | `<NOITE_REPO>/docs/noite-fila.json` |
| `NOITE_ISSUE` | número da issue |
| `NOITE_WORKTREE` | caminho absoluto da worktree da noite |
| `NOITE_HANDOFF` | `<NOITE_DIR>/handoff-<issue>.md` |

O `cwd` da sessão é a worktree.

**Arquivos em `.noite/`:**
- `lock`: JSON com `pid`, `unidade`, `noite_id` e `inicio`.
- `logs/<issue>-<n>.jsonl`: saída `stream-json` de cada sessão; `logs/verificar-<issue>-<n>.log` para o comando de verificação.
- `compactacoes/<session_id>`: um inteiro.
- `saidas/<session_id>`: um inteiro (quantas vezes o Stop bloqueou por falta de status).
- `handoff-<issue>.md`: escrito pela sessão.

**Identidade da noite:** o `noite.py` grava `noite_atual` na fila e `<!-- noite-id: ... -->` no `noite.md`. O lançador deixa o marcador `.noite/nova`; com ele, o `noite.py` começa uma noite nova (e apaga o marcador). Sem ele, é um reinício do systemd no meio da noite: o script continua a mesma noite, sem trocar o `noite.md` nem refazer a retomada. Um SIGTERM (parada da unidade, `RuntimeMaxSec`) roda o fechamento e remove o lock.

**Falhas contidas:** erro de git numa tarefa (por exemplo, branch aberta no repositório principal) vira pendência daquela tarefa e a noite segue. Todo `git` tem tempo limite e `GIT_TERMINAL_PROMPT=0`; o `claude` roda com `timeout -k 60`. Depois de cada sessão, o grupo de processos dela é encerrado, e no fim a noite procura processos que sobraram com o `NOITE_REPO` dela no ambiente. Limite de 5 h com reset em até 6 h: o script dorme até o reset, sem contar tentativa. A unidade usa `--collect`, `StartLimitIntervalSec=1h` e não reinicia nas saídas deliberadas (2, 4, 64). O `systemd-inhibit` roda como filho do `noite.py`; se o polkit negar, a noite segue com um aviso no log. Branch da fila que não começa com `noite/` é ignorada.

**Sessões:** toda sessão recebe `--add-dir <repo>/docs --add-dir <repo>/.noite`, porque roda na worktree e escreve no repositório principal, e recebe `claude_args_extra` da fila (opcional, para teste). A variável `NOITE_SESSAO` vale `executar`, `revisao` ou `publicar`. A sessão `revisao` fica fora das regras da noite que são da tarefa: o hook de saída não cobra status dela e os hooks de compactação não contam, não pedem handoff nem bloqueiam a compactação dela.

**Trabalho não salvo:** ao fim de cada sessão, se a worktree tem mudança sem commit, o script faz um commit `wip(noite): sessão <n> da #<issue>` na branch da tarefa antes de trocar de branch. Nada se perde.

**Unidade do systemd:**
```
systemd-run --user --unit claude-noite-<projeto> \
  -p Restart=on-failure -p RestartSec=60 -p StartLimitBurst=3 \
  -p RuntimeMaxSec=<teto_noite + 30 min> -p WorkingDirectory=<repo> \
  --collect -p StartLimitIntervalSec=1h -p "RestartPreventExitStatus=2 4 64" \
  --setenv=PATH=... --setenv=HOME=... \
  python3 -I ~/.claude/skills/modo-noite/noite.py <repo>
```
