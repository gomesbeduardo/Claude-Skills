# Hooks

Os hooks são scripts que o Claude Code roda em eventos fixos (antes de uma ferramenta, ao abrir a
sessão, ao fim do turno). Instrução no `CLAUDE.md` depende de o modelo lembrar dela, e o hook roda
sempre. Por isso as regras que não podem falhar (merge, processo solto, quem escreve código)
viraram hook. A ligação de cada
um está em `settings.json`, na chave `hooks`. Voltar ao [README](../README.md).

## Travas: negam a ação

| Hook | Evento | O que faz |
|---|---|---|
| [`pr-revisao.sh`](../hooks/pr-revisao.sh) e [`pr-revisao.py`](../hooks/pr-revisao.py) | Antes de Bash | Portão de PR (GitHub) e MR (GitLab). Nega abrir PR/MR sem as seções e o veredito do padrão de empresa, sem a linha `- Segurança: **sem achados**` ou `**aprovado com ajustes**` (`**bloqueado**` só em rascunho) quando há código, com a atribuição padrão do Claude Code (`Claude-Session`, link de sessão, "Generated with Claude Code") ou sem a linha final "Desenvolvido com apoio do Claude Code.". Nega `git commit` cuja mensagem não termina no trailer `Co-Authored-By: Claude <noreply@anthropic.com>` (repo em pasta temporária fica isento). Nega o merge de PR importante sem o rótulo `revisado-por-humano` e decide o merge em até 45 s, negando quando a forja não responde. `--help` passa. O portão lê o corpo do PR/MR de `--body-file` (gh) e `--description-file` (glab) e valida esse arquivo. Nega corpo vindo da entrada padrão (`-`), caminho começando por `~` ou com `*`, `?`, `[`, `]`, `{` ou `}`, e caminho que não seja arquivo comum ou passe de 1 MiB. Nega também `gh`/`glab` dentro de `env -C`/`--chdir` ou `sudo -D`, porque ele confere arquivos e repo a partir da pasta da sessão. Vale para a sessão principal e para os subagentes. Se o Python quebrar, nega por segurança todo comando de `gh`, `glab`, `git` ou `curl`. |
| [`time-de-agentes-edicao.sh`](../hooks/time-de-agentes-edicao.sh) | Antes de Write e Edit | Nega que a sessão principal edite código fora dos caminhos que o projeto declara em `.claude/time-de-agentes.json` (`opusCodaDireto`). Prosa, JSON e YAML passam. Subagente edita, menos em área sensível: `.env*`, lockfile, `package.json`, `.github/`, `.gitlab*`, `migrations` e `auth` no caminho dentro do projeto (prosa passa) e os globs da chave `sensivel`. O `revisor-seguranca` não edita nada. |
| [`recursos.sh`](../hooks/recursos.sh) | Antes de Bash | Nega processo que se solta da sessão (`nohup`, `setsid`, `disown`, `screen`, `tmux`, `&` sem `wait`) e servidor ou watch sem `timeout` de até 60 minutos, também dentro de `bash -c`. Avisa quando há menos de 2 GB livres antes de comando pesado. |
| [`forja-sozinha.py`](../hooks/forja-sozinha.py) | Antes de Bash | Nega `gh`, `glab` e `git push/fetch/pull` encadeados com `&&`, `\|`, `;`, `$(...)`, `cd`, `git -C` ou dentro de `bash -c`: assim o comando sai de `sandbox.excludedCommands` e falha no sandbox. Avisa quando a flag `dangerouslyDisableSandbox` vem num comando que já está nessa lista. Nega também `gh`/`glab` quando um argumento aponta para arquivo existente fora do repo da pasta atual e fora de `/tmp/claude-<uid>/`, ou para arquivo de segredo pelo nome (`.env*`, chaves, credenciais como `.credentials.json` e `.netrc`), conforme a [spec 001](specs/001-forja-arquivo-fora-do-repo.md). Testes em `hooks/testes/test_forja_sozinha.py`. |
| [`noite-reservada.sh`](../hooks/noite-reservada.sh) | Antes de Write e Edit | Fora do modo noite, nega escrever em qualquer caminho com `/.noite/`. |
| [`explorer-haiku.py`](../hooks/explorer-haiku.py) | Antes de chamar um agente | Trava de custo do `Explore` (Haiku): nega o brief que pede explicação (como funciona, por quê), que pergunta de fluxo ou regra sem pedir um local (onde, lista, quem chama) ou que cita área sensível (auth, permissão, segredo, credencial); isso vai para o `explorer` (Sonnet). Busca ampla, mesmo sem alvo exato, passa. Os outros agentes passam. Entrada ilegível passa. Testes em `hooks/testes/test_explorer_haiku.py`. |

## Lembretes: injetam contexto

| Hook | Evento | O que faz |
|---|---|---|
| [`time-de-agentes.sh`](../hooks/time-de-agentes.sh) | Envio de mensagem | Em pedido de desenvolvimento, lembra a sessão, numa linha, de seguir a skill `time-de-agentes` e, antes do PR/MR, a `review-pr`. Em qualquer mensagem, avisa quando o contexto passou de 300 mil tokens. |
| [`guidelines-ui.sh`](../hooks/guidelines-ui.sh) | Antes de Bash | Antes de abrir PR/MR cujo diff tem `.tsx`, `.jsx` ou `.css` fora de teste, lembra de rodar a skill `web-design-guidelines`. Não bloqueia. |
| [`auto-handoff.sh`](../hooks/auto-handoff.sh) | Depois de cada ferramenta | Ao passar de 350 mil tokens de contexto, manda a sessão gravar o handoff e pedir o `/clear`. |

## Manutenção

| Hook | Evento | O que faz |
|---|---|---|
| [`recursos-orfaos.sh`](../hooks/recursos-orfaos.sh) | Abertura de sessão | Encerra processos abertos por sessões do Claude que já morreram e lista sessões abertas há mais de 24 horas. Registro em `~/.cache/claude-lembrete/recursos.log`. |
| [`versiona-claude.sh`](../hooks/versiona-claude.sh) | Fim do turno | Commit automático do que mudou nesta pasta e push em segundo plano, suspenso se o diff tiver cara de segredo. |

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
