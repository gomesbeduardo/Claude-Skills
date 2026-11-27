# Decisões de arquitetura (ADRs)

Um ADR (Architecture Decision Record, registro de decisão de arquitetura) é um arquivo curto que guarda **uma decisão de arquitetura ou de processo que muda como se desenvolve este projeto**: o que foi decidido, o que isso obriga ou proíbe no código e, quando está registrado, o que foi considerado e descartado.

## Quando criar um ADR novo

Crie quando a decisão for **difícil de desfazer** (banco, hospedagem, autenticação, fluxo de Git, modelo de dados) ou quando ela **direciona várias partes do código** (uma regra que toda tela ou todo módulo precisa seguir). Decisão de uma tela só, ajuste visual ou regra de negócio isolada fica na spec (`docs/specs/`).

Quem escreve: a sessão principal, a partir do grilling com o responsável; o subagente `spec-writer` (Fable, escasso) só quando o ADR fixa regra de negócio, cálculo ou modelo de dados. O `reviewer-sonnet` (Sonnet, modo spec) faz a revisão básica antes de o responsável aceitar, e a palavra final é dele.

Passos:

1. Pegue o próximo número livre e crie `NNNN-titulo-curto.md` nesta pasta, com o modelo abaixo.
2. Acrescente o ADR ao índice abaixo.
3. ADR aceito não se reescreve: se a decisão mudar, crie um ADR novo, marque o antigo como "substituída por NNNN" e atualize o índice.

Antes de mudar algo que um ADR cobre, leia o ADR.

## Modelo

```markdown
# NNNN — Título

**Status:** aceita | substituída por NNNN | revista (data)
**Data:** dd/mm/aaaa

## Contexto
Por que a decisão apareceu.

## Decisão
O que ficou decidido.

## Consequências
O que isso obriga ou proíbe no código; o que fica mais difícil depois; como reverter.

## Alternativas
As consideradas e por que perderam. Se não houver registro, omita a seção.
```

## Índice

| ADR | Tema | Status |
|---|---|---|
| [0001](0001-init.md) | Decisões de nascimento do projeto | aceita |
