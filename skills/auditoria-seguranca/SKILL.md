---
name: auditoria-seguranca
description: Auditoria de segurança do repositório inteiro, para achar falha que já existe, fora de qualquer PR. Divide o repo em áreas, roda um revisor-seguranca por área no modo auditoria, confere cada achado no código e abre uma issue por achado confirmado. Só roda quando o responsável digita /auditoria-seguranca, sempre numa sessão nova. A revisão de segurança de cada PR continua com o revisor-seguranca no modo PR, pela review-pr.
disable-model-invocation: true
---

# Auditoria de segurança do repositório

Procura vulnerabilidade explorável que já está no código, área por área. Não corrige nada: cada achado confirmado vira uma issue, e a correção segue o fluxo normal (spec quando mexe em regra, `worker` com teste, revisão do PR).

Rode uma vez por projeto e de novo depois de mudança grande (auth nova, troca de banco, API nova exposta). Custa de 3 a 6 agentes Opus em esforço high.

## 0. Sessão nova

Esta skill começa sempre numa sessão nova, aberta pelo responsável com `/auditoria-seguranca` (opcionalmente seguido da pasta do repo). Se a sessão já tem outro trabalho no contexto, pare e peça para abrir uma nova: a auditoria lê muito código, e o relatório dos revisores precisa de espaço.

## 1. Contexto

1. `git remote get-url origin` para escolher `gh` ou `glab` (skill `forja`).
2. Veja se o repositório é público (`gh repo view --json visibility --jq .visibility`, ou `glab repo view`). **Repo público: nenhum achado vai para issue**, porque issue pública ensina o ataque. Nesse caso o resultado fica em `docs/seguranca/auditoria-AAAA-MM-DD.md`, local e sem commit, e o responsável decide o canal.
3. Leia o `CLAUDE.md` do projeto, a lista de áreas sensíveis (`.claude/time-de-agentes.json`, se existir) e as issues abertas com o rótulo `seguranca`, para não abrir issue repetida.

## 2. Áreas

Monte de 3 a 6 áreas a partir da estrutura do repo (pastas de rotas, middleware, banco e migrations, upload, integrações, jobs). Cada área tem pastas e um tema de ameaça, por exemplo:

| Área | Pastas | Tema |
|---|---|---|
| Auth e sessão | `src/auth/`, `src/middleware/` | login, token, expiração, sessão, segredo |
| Rotas e autorização | `src/api/` | checagem de papel e de dono, IDOR, tenant |
| Banco | `supabase/migrations/`, `src/db/` | RLS, `SECURITY DEFINER`, SQL cru |
| Arquivos e integrações | `src/upload/`, `src/integracoes/` | caminho de arquivo, SSRF, webhook sem assinatura |

Leitura pequena da estrutura é sua; inventário grande de arquivos vai ao `Explore`. Mostre as áreas ao responsável por modal, com o custo estimado (um agente Opus por área), e siga com a resposta.

## 3. Revisores em paralelo

Uma mensagem só, com uma chamada `Agent` por área, `subagent_type: revisor-seguranca`, sem trocar modelo nem esforço. Brief em inglês, com:

- `Mode: audit.` A pasta do repo (caminho absoluto) e as pastas da área.
- O tema de ameaça da área, pedido com escopo ("audit the routes in `src/api/` for missing role or ownership checks, IDOR and tenant filtering"), nunca um "find all vulnerabilities" genérico.
- O que as outras áreas cobrem, para ele não sair da dele.
- As áreas sensíveis do projeto, se o `CLAUDE.md` listar.

## 4. Verificação (você, achado por achado)

Para cada achado dos revisores:

1. Abra o `arquivo:linha` e siga o caminho da entrada ao ponto de uso. Procure a validação, o guard ou a política que anularia o achado, inclusive fora da área do revisor (um middleware global, uma política RLS em outra migration).
2. Classifique: **confirmado**, **provável** (sem prova completa, vira issue marcada como "a confirmar") ou **descartado** (diga onde está a proteção).
3. Junte achados repetidos entre áreas num só.

Gravidade e cenário de exploração ficam como o revisor escreveu, salvo se a verificação mostrar outra coisa; aí diga o que mudou e por quê.

## 5. Issues

Mostre ao responsável, por modal, a lista de achados confirmados e prováveis (título, gravidade, `arquivo:linha`) e pergunte se abre as issues. Com o sim, a `forja` abre uma issue por achado, com o rótulo `seguranca` (cria o rótulo se não existir) e o corpo em português, que passa pela `stop-slop`:

- O problema em uma frase, `arquivo:linha` e a gravidade.
- O cenário de exploração em passos.
- A correção proposta e o teste que provaria a correção.
- "A confirmar", quando for provável.

Repo público: nada de issue (passo 1); o arquivo local fica com o mesmo conteúdo.

## 6. Relatório ao responsável

- Áreas cobertas e o que ficou fora, com o motivo.
- Achados confirmados e prováveis, com o link de cada issue.
- Descartados, uma linha cada, com a proteção encontrada.
- O que não deu para verificar.
- Próximo passo recomendado, em geral a issue mais grave.
