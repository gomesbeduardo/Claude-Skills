# Agentes

Os 7 subagentes de `agents/`. Cada um faz uma coisa só: quem escreve a spec não escreve o código,
só o `worker` escreve código, e quem implementa não revisa o próprio trabalho. Nenhum deles vê a
conversa da sessão principal, então tudo o que precisam vai no brief, e os briefs são em inglês
para gastar menos token. Se um projeto tem `.claude/agents/` com os mesmos nomes, os do projeto
vencem. Voltar ao [README](../README.md).

| Agente | Modelo e esforço | Ferramentas | Função |
|---|---|---|---|
| [`explorer`](../agents/explorer.md) | Sonnet, médio | Só leitura | Mapeia arquivos, camadas e padrões e devolve um resumo curto, para a sessão principal não ler o código no próprio contexto. |
| [`explorer-haiku`](../agents/explorer-haiku.md) | Haiku, baixo | Só leitura | Busca de alvo claro: onde fica um arquivo, símbolo, rota ou texto, quem chama uma função, lista de arquivos. Devolve `arquivo:linha` com o trecho e diz o que não achou. Pergunta de "como funciona" ele devolve com `NEEDS EXPLORER:`. Existe para a sessão principal não gastar contexto encadeando buscas. |
| [`researcher`](../agents/researcher.md) | Sonnet, médio | Só leitura | Pesquisa documentação externa e API de biblioteca em fonte primária e devolve os fatos com link. |
| [`worker`](../agents/worker.md) | Sonnet, médio | Todas | Implementa uma fatia já planejada com TDD e devolve o vermelho e o verde observados. Carrega a skill `principios-de-codigo`. |
| [`spec-writer`](../agents/spec-writer.md) | Fable, médio | Sem shell | Escreve spec e ADR de regra de negócio, cálculo ou modelo de dados. Carrega a skill `write-spec`. Não fala comigo: devolve o arquivo e as perguntas abertas. |
| [`code-reviewer`](../agents/code-reviewer.md) | Opus, alto (Fable, médio, na revisão final de alto risco) | Só leitura | QA e dev sênior: roda teste, typecheck e lint, tenta quebrar o código e devolve achados com `arquivo:linha` e prova. Carrega a skill `principios-de-codigo`. |
| [`advisor-opus`](../agents/advisor-opus.md) | Opus, extra alto | Só leitura | Segundo olhar sobre o plano ou o "pronto" de uma tarefa muito longa, de várias etapas, que não termina em PR/MR. |

## Regras que valem para todos

- **Rótulo com sentido.** Cada chamada leva no `description` a fatia ou a pergunta em português
  ("Fatia 2: filtro de competência", "Onde se calcula o SLA"), nunca só o tipo do agente.
- **Brief completo na primeira vez.** `SendMessage` serve para responder dúvida do agente, não
  para completar o brief nem acrescentar escopo.
- **Trecho, não documento.** O brief copia o trecho da spec ou do plano que vale para a tarefa;
  o agente não lê PRD, plano ou spec inteiros.
- **Comandos de forja sozinhos na linha.** `gh`, `glab`, `git push` e afins só saem do sandbox
  quando rodam sem `cd`, `&&`, `|` ou `>` no mesmo comando.

## Worker em detalhe

- Para e devolve sem editar se a fatia tocar área sensível: auth, sessão e permissões, segredos,
  schema e migration de banco, dependências, CI e deploy.
- Teto de cerca de 40 chamadas de ferramenta e teto de diff do brief. Passou, devolve `BLOCKED`.
- Testes de aceite ficam congelados depois do vermelho; teste afrouxado para passar volta.
- Regra do projeto que restringe execução (suíte completa, e2e, testes mobile, navegador, README)
  vence as instruções do agente.
- Encerra o servidor que subiu, com os processos filhos, e confere que a porta ficou livre.
- Status de volta: `DONE`, `DONE_WITH_CONCERNS` (quando há erro ou aviso que ele não explicou),
  `NEEDS_CONTEXT` ou `BLOCKED`.

## Code-reviewer em detalhe

- Começa pelo veredito "bloqueado" e só sobe quando o código prova que merece.
- Gravidade: crítico, alto, médio, baixo. Só entra como achado o que tem confiança alta (leu o
  caminho inteiro ou rodou e viu a falha) ou média (uma premissa sem execução, dita na prova).
- Teto de cerca de 30 chamadas e de 35 linhas no relatório.
- Nunca chama a ferramenta `advisor`, porque seria uma revisão a mais.
