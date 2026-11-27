# Hooks

Os hooks são scripts que o Claude Code roda em eventos fixos (antes de uma ferramenta, ao abrir a
sessão, ao fim do turno). Instrução no `CLAUDE.md` depende de o modelo lembrar dela, e o hook roda
sempre. Por isso as regras que não podem falhar (merge, processo solto, quem escreve código)
viraram hook. A ligação de cada
um está em `settings.json`, na chave `hooks`. Voltar ao [README](../README.md).

## Travas: negam a ação

| Hook | Evento | O que faz |
|---|---|---|
| [`pr-revisao.sh`](../hooks/pr-revisao.sh) e [`pr-revisao.py`](../hooks/pr-revisao.py) | Antes de Bash | Portão de PR (GitHub) e MR (GitLab). Nega abrir PR/MR sem as seções e o veredito do padrão de empresa e nega o merge de PR importante sem o rótulo `revisado-por-humano`. Vale para a sessão principal e para os subagentes. Se o Python quebrar, nega por segurança todo comando de `gh`, `glab`, `git` ou `curl`. |
| [`time-de-agentes-edicao.sh`](../hooks/time-de-agentes-edicao.sh) | Antes de Write e Edit | Nega que a sessão principal edite código fora dos caminhos que o projeto declara em `.claude/time-de-agentes.json` (`opusCodaDireto`). Prosa, JSON e YAML passam; subagentes passam sempre. |
| [`recursos.sh`](../hooks/recursos.sh) | Antes de Bash | Nega processo que se solta da sessão (`nohup`, `setsid`, `disown`, `screen`, `tmux`, `&` sem `wait`) e servidor ou watch sem `timeout` de até 60 minutos. Avisa quando há menos de 2 GB livres antes de comando pesado. |
| [`noite-reservada.sh`](../hooks/noite-reservada.sh) | Antes de Write e Edit | Fora do modo noite, nega escrever em qualquer caminho com `/.noite/`. |
| [`explorer-haiku.py`](../hooks/explorer-haiku.py) | Antes de chamar um agente | Trava de custo do `explorer-haiku`: nega o brief sem alvo concreto (nome entre crases, caminho, texto entre aspas ou identificador), o que pede entendimento, regra, cálculo ou área sensível (vai para o `explorer`) e o brief com mais de 2.000 caracteres. Os outros agentes passam. Entrada ilegível passa. Testes em `hooks/testes/test_explorer_haiku.py`. |

## Lembretes: injetam contexto

| Hook | Evento | O que faz |
|---|---|---|
| [`time-de-agentes.sh`](../hooks/time-de-agentes.sh) | Envio de mensagem | Em pedido de desenvolvimento, lembra a sessão de seguir a skill `time-de-agentes`: completo no primeiro pedido e a cada oito, uma linha nos outros. |
| [`guidelines-ui.sh`](../hooks/guidelines-ui.sh) | Antes de Bash | Antes de abrir PR/MR cujo diff tem `.tsx`, `.jsx` ou `.css` fora de teste, lembra de rodar a skill `web-design-guidelines`. Não bloqueia. |
| [`auto-handoff.sh`](../hooks/auto-handoff.sh) | Depois de cada ferramenta | Ao passar de 350 mil tokens de contexto, manda a sessão gravar o handoff e pedir o `/clear`. |

## Manutenção

| Hook | Evento | O que faz |
|---|---|---|
| [`recursos-orfaos.sh`](../hooks/recursos-orfaos.sh) | Abertura de sessão | Encerra processos abertos por sessões do Claude que já morreram e lista sessões abertas há mais de 24 horas. Registro em `~/.cache/claude-lembrete/recursos.log`. |
| [`versiona-claude.sh`](../hooks/versiona-claude.sh) | Fim do turno | Commit automático do que mudou nesta pasta e push em segundo plano, suspenso se o diff tiver cara de segredo. |

## Específicos de um projeto ou desta máquina

| Hook | Evento | O que faz |
|---|---|---|
| [`pad-sync.py`](../hooks/pad-sync.py) | Abertura de sessão | Só no projeto dash-asten: atualiza no Pad (o painel de entregas) a etapa que o GitLab já sabe. |
| [`pad-em-dia.py`](../hooks/pad-em-dia.py) | Fim do turno | Só no dash-asten: cobra a atualização do Pad depois de commit, push, MR ou mudança de spec. |
| `~/dev/portfolio/scripts/sync.py` e `lembrete.py` | Abertura e fim | Ficam no repositório do portfólio, fora daqui. Numa máquina sem essa pasta, apague as duas entradas do `settings.json`. |

## Ferramentas de apoio

- [`hooks/pr-fluxo`](../hooks/pr-fluxo): registra se um repo usa PR/MR. `~/.claude/hooks/pr-fluxo com`
  faz o push consultar o rótulo na forja; `~/.claude/hooks/pr-fluxo sem` libera push direto. Os
  registros ficam em `hooks/dados/pr-fluxo.json`.
- `.claude/pr-review.json` (nesta pasta): diz ao portão de PR que este repositório não usa PR e
  aceita push direto na `main`.

## Como depurar um hook

- Rodar o Claude Code com `--debug` mostra a entrada e a saída de cada hook.
- Para testar fora do Claude Code, mande um JSON parecido com o do evento pela entrada padrão:
  `echo '{"tool_input":{"command":"gh pr create"},"cwd":"'$PWD'"}' | ~/.claude/hooks/guidelines-ui.sh`.
- Hook negou e a ação era legítima: corrija a configuração do projeto (por exemplo, o
  `.claude/time-de-agentes.json`), nunca contorne pelo shell.
