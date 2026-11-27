---
id: doc-governance
title: "Governança da documentação"
group: core
doc: documentation
travas: Decisão e procedimento vão no documento responsável, com link em vez de cópia; nada de um arquivo por ajuste ou tela | Regra mora no AGENTS.md/CLAUDE.md e valor de token mora no CSS; a doc aponta para eles
decisoes: O README é protegido (só muda quando o responsável pede essa mudança explicitamente) ou entra no fluxo normal de doc? | Onde fica o documento de estado do projeto e quem o atualiza?
toggle: core
order: 25
placeholders: []
---

## Governança da documentação

### Onde cada coisa mora

- **Regra para agentes e para o time:** `AGENTS.md` (índice) e `docs/agents/*.md` (detalhe). O `CLAUDE.md` traz só as travas e os ponteiros.
- **Valor de token** (cor, tipografia, espaçamento, raio): no CSS do design system. A doc descreve o uso e aponta para o arquivo, sem copiar valores.
- **Decisão difícil de desfazer:** ADR em `docs/adr/`. Decisão de uma tela ou regra isolada: na spec dela.
- **Evolução do projeto:** o histórico do git. A doc descreve o estado atual.

### Como escrever

- Cada decisão ou procedimento é escrito uma vez, no documento responsável por aquele assunto, e os outros apontam para ele com link. Nada de um arquivo novo por ajuste ou por tela.
- Doc de arquitetura cobre fronteiras, dependências, organização e decisões estruturais, e separa o que existe no checkout atual do que está planejado.
- Doc de estado resume o estado atual e a última validação (data, comando, resultado), sem transcrição de ferramenta nem histórico de tentativas.
- Mudança de padrão visual atualiza o CSS e a doc do design system na mesma tarefa.
- Decisão ainda em aberto (CI/CD, deploy, segredos de produção, observabilidade, versionamento) fica numa tabela de pendências com o status "Pendente". Ninguém a define por conta própria no meio de outra tarefa.
- Doc que descreve teste ou verificação diz o que ela prova e o que só a verificação real prova (teste com serviço simulado não prova a integração).
