---
id: ui-conventions
title: "Convenções de UI"
group: core
doc: ui-conventions
travas: Design system obrigatório: todo componente de tela novo ou alterado usa os componentes prontos e os tokens do DS — nada de controle nativo estilizado à mão nem cor/tamanho literal | Skeleton espelha o layout real — atualizar loading.tsx no mesmo commit | Todo elemento interativo com cursor-pointer
decisoes: Qual design system e quais tokens (cor, tipografia, espaçamento, sombra) o projeto usa, e onde moram os componentes prontos (ex.: src/components/ui num projeto shadcn)?
toggle: core
order: 17
placeholders: []
---

## Convenções de UI

### Design system obrigatório

Todo componente de tela novo ou alterado usa o **design system do projeto**: os **componentes prontos** (os que moram na pasta de componentes do DS — num projeto shadcn, `src/components/ui`) e os **tokens** de cor, tipografia, espaçamento e sombra. Nada de controle nativo estilizado à mão (`<select>`, `<button>`, `<input>` com classes próprias) quando o DS tem o componente equivalente, e nada de cor ou tamanho literal (`#fff`, `rgb()`, `13px`) quando o DS tem token. Se falta o componente ou o token, a falta é levada ao responsável — o componente entra no DS, não é improvisado na tela.

Qual DS e quais tokens este projeto usa é uma decisão de nascimento: registrar aqui (e no ADR de INIT) o nome do DS, onde os componentes e os tokens moram e como acrescentar um novo. Os briefs de `worker` citam o DS e os componentes a usar; a revisão do diff (`reviewer-opus` na fatia, `pr-reviewer` no fim) confere isso antes do merge.

### Revisão visual

Os revisores (`reviewer-sonnet`, `reviewer-opus` e `pr-reviewer`) leem código e não veem a tela, então a **revisão visual é da sessão principal**: em mudança de UI, abrir o dev server, tirar o screenshot e conferir contra a **prancha aprovada** e contra o design system, **antes** de pedir o code review. O screenshot pode ir no brief do revisor para ele conferir algo junto. Mudança visual sem prancha aprovada não começa (ver `docs/agents/spec-first.md`).

### Skills de UI

Skill de frontend (design, composição, boas práticas de React, shadcn, diretrizes de interface) é orientação, aplicada só quando cabe:

- No início do trabalho, dizer quais skills de UI vão ser usadas e ler só as regras pertinentes, sem carregar o guia compilado inteiro.
- O design system, a arquitetura e as regras deste projeto passam por cima da recomendação genérica da skill. Migração em massa sugerida por skill (trocar padrão de ref, de contexto, de biblioteca) não entra sem pedido.
- Skill não autoriza dependência nova nem gerador: nada de `shadcn init` ou `add --all`, e `pnpm dlx` também baixa pacote, então pede confirmação. Antes de copiar exemplo recente, conferir a API do componente instalado; componente que não está no repo não é dependência instalada.
- MCP só conta como disponível quando a ferramenta responde. Skill não conecta MCP nem configura serviço global.
- Revisão de interface feita lendo código não prova comportamento nem responsividade no navegador: o relatório diz o que não foi visto na tela.

### Loading states

Toda rota que faz fetch tem `loading.tsx` com `<Skeleton />`. O skeleton **espelha a estrutura real** (mesmo layout, número de elementos, nesting). Quando alterar estrutura de página, atualizar `loading.tsx` no mesmo commit.

### Pending / async

Para formulário ligado a server action, o padrão idiomático React 19 é `useActionState` (estado + pending do form) e, no botão de submit aninhado, `useFormStatus` — evita fio manual de `isPending` espalhado pelo componente. Botão de submit mostra `<Loader2 className="animate-spin" />` enquanto `pending` for `true`.

Para ação disparada fora de um form (ex: botão solto chamando server action via `useTransition`), `isPending` manual + `disabled={isPending}` continua válido.

### `cursor-pointer`

Todo elemento interativo renderiza com `cursor-pointer`. Compor em cima de `Button` resolve por padrão. Quando custom for inevitável, adicionar explícito.

### Dialog vs AlertDialog

- `AlertDialog` — não fecha por Esc/click-fora. Usar quando fechar acidentalmente é ruim (confirmar delete, cancelar operação em andamento).
- `Dialog` — fecha por Esc/click-fora. Modal genérico (criar/editar entidade).

### Acessibilidade

A meta é WCAG 2.2 nível AA, tratada como objetivo de projeto e não como certificação. Na prática:

- Controle interativo com área de toque de pelo menos 36 px em ponteiro fino (mouse) e 48 px em ponteiro grosso (toque), via `@media (pointer: coarse)` ou token do DS.
- Contraste de texto de 4,5:1 (3:1 em texto grande e em borda de controle), conferido nos tokens, não tela a tela.
- Foco visível em todo controle e ordem de foco igual à ordem visual; nada de `outline: none` sem substituto.
- Todo controle tem nome acessível (rótulo visível, `aria-label` só quando não há texto) e erro de formulário ligado ao campo (`aria-describedby`).
- O relatório da revisão visual diz o que foi conferido com teclado e leitor de tela e o que não foi.

### Empty states

Nunca `<p>Nenhum resultado</p>` solto. Usar componente `<EmptyState />` com ícone, título, descrição e action button opcional.
