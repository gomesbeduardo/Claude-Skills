# Claude-Skills

Configuração pessoal do Claude Code: a pasta `~/.claude` desta máquina, versionada no GitHub
(`gomesbeduardo/Claude-Skills`, privado). Aqui ficam as instruções globais, os agentes, as skills,
os hooks e as preferências que valem em todos os projetos.

## Por que existe

Comecei usando o Claude Code com a configuração padrão e esbarrei em quatro problemas:

1. **Custo.** Uma sessão no Opus lendo código, rodando teste em loop e revisando o próprio trabalho
   gastava contexto e limite semanal rápido demais. A semana de 13 a 19/10/2026 virou a linha de
   base: 56% do gasto era o contexto da sessão principal.
2. **Qualidade irregular.** Sem spec, sem critério de aceite e sem revisão independente, o "pronto"
   dependia de quem tinha implementado conferir a si mesmo.
3. **Ações perigosas.** Push, merge, servidor esquecido rodando e comandos que derrubavam a máquina
   precisavam de trava, não só de instrução.
4. **Perda de configuração.** Mudança em skill ou hook sem histórico não tinha como ser desfeita.

A resposta foi montar um time de agentes com papéis separados (o Opus coordena, o Sonnet faz o
volume, o Fable entra só em alto risco), escrever o processo em skills, colocar travas em hooks e
versionar tudo aqui, com um commit automático a cada turno.

## Mapa

| Seção | O que tem | Detalhe |
|---|---|---|
| Fluxo de trabalho | Como uma tarefa anda do pedido ao PR/MR: critérios de aceite, spec, fatias, revisão, modo noite | [docs/fluxo.md](docs/fluxo.md) |
| Agentes | Os 7 agentes de `agents/`: modelo, função e o que cada um não pode fazer | [docs/agentes.md](docs/agentes.md) |
| Skills | As skills próprias por assunto, as de terceiros e como chamar cada uma | [docs/skills.md](docs/skills.md) |
| Hooks | As 13 travas e lembretes ligados no `settings.json`, com o evento e o que bloqueiam | [docs/hooks.md](docs/hooks.md) |
| Configuração | `CLAUDE.md`, `settings.json`, barra de status, plugins, versionamento e instalação numa máquina nova | [docs/configuracao.md](docs/configuracao.md) |
| Procedência | De onde veio cada skill de terceiro e quais foram alteradas aqui | [skills/SOURCES.md](skills/SOURCES.md) |

## Uso rápido

O Claude Code lê esta pasta sozinho; não há nada para rodar no dia a dia. Os pontos de contato
mais comuns:

```text
/time-de-agentes        carregada sozinha em pedido de desenvolvimento (o hook lembra)
/write-spec             escrever ou auditar uma spec em docs/specs/
/pr-reviewer <branch>   revisão final, de preferência numa sessão nova, antes do PR/MR
/review-pr              abrir o PR/MR no padrão de empresa depois da revisão
/project-init           começar um projeto novo do zero
/project-onboarding     entrar num projeto que já existe
/modo-noite preparar    montar a fila de tarefas para rodar sem supervisão
/medir-tokens           comparar o gasto com a linha de base
```

## O que fica fora do repositório

O `.gitignore` é uma lista de permissão: só entra o que foi escrito à mão (`CLAUDE.md`,
`settings.json`, `statusline.sh`, `agents/`, `hooks/`, `skills/`, `docs/`, as listas de plugins e
o `skills-lock.json`). Conversas, cache, credenciais, telemetria, memória de projeto e o código dos
plugins ficam de fora. Antes de cada push, o hook de versionamento procura padrões de token e
chave privada no diff e suspende o envio se achar algum.

## Linha do tempo

O hook `Stop` (`hooks/versiona-claude.sh`) faz um commit ao fim de cada turno em que algo
versionado mudou e envia ao GitHub em segundo plano. Push que falha fica para o próximo turno, com
o motivo em `~/.claude/versiona-claude.log`.

```sh
git -C ~/.claude log --stat                              # o que mudou e quando
git -C ~/.claude diff <commit> -- <arquivo>              # comparar com uma versão antiga
git -C ~/.claude restore --source <commit> -- <arquivo>  # voltar um arquivo
git -C ~/.claude revert <commit>                         # desfazer um commit inteiro
```
