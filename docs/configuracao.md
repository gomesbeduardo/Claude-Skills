# Configuração

Os arquivos de configuração da raiz, o versionamento e como montar tudo numa máquina nova.
Voltar ao [README](../README.md).

## `CLAUDE.md`

Instruções globais, lidas em toda sessão de todo projeto. As seções, na ordem do arquivo:

| Seção | Resumo |
|---|---|
| Time e modelos | A sessão fica no Opus e nunca troca de modelo; o volume vai para subagentes Sonnet; o Fable só em alto risco. |
| Revisão | No máximo duas por entrega. Detalhe em [fluxo.md](fluxo.md). |
| Spec antes do código | Toda mudança de comportamento ou de tela começa por uma spec curta, aprovada por mim. |
| Um agente, uma função | Quem escreve a spec não escreve o código; quem implementa não revisa. |
| Issues antes de trabalho novo | A sessão lê as issues abertas e encaixa as que tratam do mesmo assunto. |
| Critérios de aceite | Checklist binário na primeira mensagem, com o limite de cada prova. |
| Regra de negócio e design system | Não presumir regra; tela usa os componentes e tokens do projeto. |
| Respostas | Tom direto, texto pela skill `stop-slop`, formato fixo da resposta final, decisões por modal. |
| Skills | Toda skill mora e é editada em `~/.claude/skills`, neste repositório. |
| Commits, PR/MR e forja | `gh` ou `glab` pela origem, trailer do commit, padrão de PR/MR, comandos de forja sozinhos na linha. |
| Processos e memória | Servidor com `timeout`, nada de processo solto, suíte completa só com autorização. |
| Sessões | Teto de 350 mil tokens, handoff e `/clear`. |
| Modo noite | O que a fila autoriza e o que nunca autoriza. |

## `settings.json`

| Chave | Valor atual | Por quê |
|---|---|---|
| `model` | `opus[1m]` | Sessão principal no Opus com janela de 1 milhão de tokens. |
| `effortLevel` | `high` | Esforço padrão da sessão principal. |
| `advisorModel` | ausente | Sem a chave, a ferramenta `advisor` fica desligada. Para uma sessão só: `claude --advisor fable` (ou `opus`). O `/advisor <modelo>` dentro da sessão grava a escolha aqui e vale para as próximas sessões; `/advisor off` desliga de novo. Ligada, entra uma vez por entrega (ver [fluxo.md](fluxo.md)). |
| `outputStyle` | `Concise` | Respostas curtas, com o resultado primeiro. |
| `autoCompactWindow` | `400000` | Compacta antes de a sessão ficar cara; o handoff dos 350 mil vem antes disso. |
| `env.CLAUDE_CODE_DISABLE_AUTO_MEMORY` | `1` | Sem memória automática: o que vale fica escrito no `CLAUDE.md` e nas skills. |
| `sandbox` | ligado | Cada comando Bash roda isolado. `gh`, `glab`, `git fetch`/`pull`/`push`/`clone`/`ls-remote` e `docker` estão em `excludedCommands`, para usar a credencial do keyring, e só saem do sandbox quando rodam sozinhos na linha. |
| `hooks` | 13 entradas | Ver [hooks.md](hooks.md). |
| `statusLine` | `statusline.sh` a cada 10 s | Ver abaixo. |
| `enabledPlugins` | 18 plugins | Ver abaixo. |

## `statusline.sh`

A barra de status mostra o modelo, o contexto usado, a branch do git e os limites de uso de 5 horas
e 7 dias. Recebe o JSON de status pela entrada padrão e precisa do `jq`.

## Plugins

A lista dos instalados fica em `plugins/installed_plugins.json` e a dos marketplaces em
`plugins/known_marketplaces.json`; o código dos plugins não é versionado. Os de uso diário são o
`frontend-design` e o `impeccable` (interface), o `playwright` (navegador em teste e2e) e o
`superpowers`. Os plugins `@synced` vêm da sincronização da conta e ficam em `skills/synced/`, fora
do git.

## Versionamento

- O `.gitignore` é uma lista de permissão: tudo fica de fora, menos o que ele libera com `!`.
  Para versionar uma pasta nova na raiz, acrescente `!/<pasta>/` nele.
- O hook `versiona-claude.sh` faz o commit no fim de cada turno com a data e os arquivos tocados,
  e o push para `origin/main` em segundo plano. Este repositório não usa PR: o push direto na
  `main` foi liberado em 19/10/2026 (`.claude/pr-review.json`).
- O `skills-lock.json` é uma cópia de `~/.agents/.skill-lock.json`, a lista do instalador
  `npx skills`. A procedência legível está em [SOURCES.md](../skills/SOURCES.md).

## Máquina nova

1. Instale `git`, `jq`, `python3`, `node`, `gh` e `glab`, e faça `gh auth login` e `glab auth login`.
2. Clone o repositório no lugar da configuração (com o Claude Code fechado):
   `git clone https://github.com/gomesbeduardo/Claude-Skills.git ~/.claude`.
3. Abra o Claude Code e reinstale os plugins da lista em `plugins/installed_plugins.json` com
   `/plugin`.
4. Apague do `settings.json` as entradas de hook que apontam para pastas que não existem nessa
   máquina (`~/dev/portfolio/...`) e o `autoMode.environment`, que descreve esta máquina.
5. Para o relatório semanal de tokens, instale o timer que está em `skills/medir-tokens/systemd/`
   no systemd do usuário e ligue com `systemctl --user enable --now claude-medir-tokens.timer`.
6. Confira: abra uma sessão num projeto, peça uma tarefa de desenvolvimento e veja o lembrete da
   `time-de-agentes` aparecer, e rode `git -C ~/.claude status` para ver a pasta limpa.
