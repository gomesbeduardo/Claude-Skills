<!--
Escreva para quem não acompanhou o trabalho: sem jargão interno, e cada código citado
(spec 003, ADR 0002, #71) com uma cláusula dizendo o que é. Título em Conventional Commits.
As seções Contexto, O que mudou, Como testar, Riscos e Revisão são obrigatórias:
o hook global pr-revisao.sh nega a abertura do PR sem elas e sem o veredito do `pr-reviewer`.
-->

## Contexto
<!-- O problema e por que agora. Links: spec (docs/specs/NNN-…), ADR (docs/adr/NNNN-…), issue. -->

## O que mudou
<!-- Um comportamento ou arquivo por linha, com o antes e o depois em linguagem simples. -->
- 

## Como testar
<!-- Passos que outra pessoa consegue repetir: comandos, dados de teste, tela e clique. -->
1. 

## Evidências
<!-- Saída dos testes (o vermelho antes do verde de cada fatia), lint/typecheck/build, screenshot antes e depois quando muda tela. -->

## Riscos e rollback
<!-- O que pode quebrar (dados, compatibilidade, outras telas, desempenho) e como reverter. -->

## Fora do escopo
<!-- O que ficou de fora de propósito. -->

## Revisão
- PR reviewer (Fable): **<veredito>** <!-- quem fez a revisão final: Fable em PR de alto risco (área sensível, regra de negócio, cálculo ou dado, portão de PR), Opus no resto (troque o nome). Troque <veredito> por UM destes: aprovado | aprovado com ajustes | bloqueado | dispensado (bloqueado só em rascunho; dispensado só para PR só de doc comum) -->
- O que mudou / onde / por quê: <!-- uma linha cada, traduzida do resumo do revisor -->
- Achados:

  | # | Gravidade | Eixo | Arquivo:linha | Problema | O que foi feito |
  |---|---|---|---|---|---|
  <!-- Gravidade: crítico, alto, médio, baixo. Eixo: Padrões (regras e travas do projeto) ou Spec (a spec aprovada). Crítico, alto e médio são corrigidos na correção automática (a cada rodada, quem implementou corrige com teste e o revisor confere de novo, até 3 rodadas) ou justificados com prova. Trava do projeto quebrada é sempre crítico. -->

- Recomendações (baixos que ficaram, com a sugestão):
- Correção automática: <!-- quantas rodadas; se parou antes de limpar, por quê -->
- Selos por revisor, postos pela sessão principal depois de abrir: `revisado-por-fable` (veredito aprovado, ou aprovado com ajustes com todo achado crítico, alto e médio fechado na correção automática; baixo não bloqueia), `revisado-por-opus` e `revisado-por-sonnet` (revisões do `reviewer-opus` ou do `reviewer-sonnet` fechadas, sem achado crítico, alto ou médio aberto; `revisado-por-opus` também marca a revisão final de PR de risco comum), `revisado-por-codex` (só quando o revisor adversário estiver ligado). Selo informa; não libera merge.
- Revisão humana: PR importante (código, regra, spec, ADR, deploy, banco, API, ou para a branch de produção) só faz merge com o rótulo `revisado-por-humano`, posto pelo responsável depois do último commit.

## Checklist
- [ ] Spec conferida item a item (critérios e testes de aceite)
- [ ] Testes novos escritos antes do código e vistos falhando
- [ ] Lint, typecheck, testes e build verdes
- [ ] Componentes e tokens do design system (nada de controle nativo estilizado à mão nem cor/tamanho literal)
- [ ] Docs atualizadas (`docs/agents/`, spec, ADR)

Desenvolvido com apoio do Claude Code.
