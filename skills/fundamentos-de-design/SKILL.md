---
name: fundamentos-de-design
description: Use ao criar, revisar ou auditar qualquer tela, componente, design do Claude Design ou design system, em projeto atual ou novo. Cobre raio de cantos aninhados, cor (acento, tokens, contraste, modo escuro), tipografia, espaçamento e layout, sombra e elevação, interação (estados, formulários, controle desabilitado, barra de busca, gestos, toast) e movimento (duração, curva, movimento reduzido), com regra, motivo e fonte.
---

# Fundamentos de design

Regras de base de UI que valem em qualquer projeto e em qualquer superfície (código no Claude Code, design e design system no Claude Design). Cada regra traz o motivo e a fonte, e diz se é norma, prática convergente de design systems ou heurística de designer, para você saber quanto peso dar a ela.

## Precedência

1. O design system do projeto e o brief mandam sobre esta skill quando conflitam (tokens, componentes, README). Esta skill não cria cor nem raio fora dele. Ela decide o que o sistema deixou em aberto e aponta onde o sistema quebra uma regra: diga ao responsável qual regra, com o exemplo da tela. A exceção precisa estar escrita no projeto; sem registro, vale a regra desta skill. Regra que existe só para o PathWise fica na skill do projeto (`pathwise-design-system`), não aqui.
2. Norma de acessibilidade (WCAG 2.2) passa por cima de gosto e de marca.
3. Heurística marcada como tal pode ser ajustada a olho. Quando ajustar, diga o valor usado e por quê.

## Arquivos

- `raio.md`: elemento arredondado dentro de outro (botão em card, imagem em card, input em barra, card em modal), escala de raio, pílula, squircle, anel de foco.
- `cor.md`: montar ou revisar paleta, onde o acento pode aparecer, tokens semânticos, contraste, modo escuro (fundo tingido, sem preto puro), cor de status, daltonismo.
- `tipografia-e-espaco.md`: tamanho de texto, medida da linha, pesos e fontes, escala de espaçamento, alinhamento, alvo de toque, layout responsivo e ordem de foco.
- `sombra.md`: níveis de elevação, como montar a sombra, sombra no modo escuro e por que não animar o valor dela.
- `interacao.md`: estados de controle, botão desabilitado, formulário e envio, barra de busca, gestos, tooltip, toast e drawer, toque no celular, escrita de interface.
- `movimento.md`: decidir se anima, duração, curva, propriedades que podem animar, interrupção, movimento reduzido.
- `vocabulario.md`: os 25 termos de design para spec, brief e revisão, com o arquivo que tem a regra de cada um.

Leia o arquivo do tópico antes de aplicar a regra pela primeira vez na tarefa.

## Regras curtas

Raio
1. Raio interno = raio externo − borda − padding. Os dois arcos partilham o centro e a folga fica igual em toda a volta.
2. Com folga entre pai e filho, o filho nunca repete o raio do pai: o canto engorda e o par deixa de parecer um objeto só.
3. Quando a conta chega perto de 0, use um piso. Quando o filho fica longe da borda, ele volta ao raio próprio. Ponto de partida: piso de metade do raio externo; raio próprio a partir de folga igual a 2× o raio externo. Essa é uma heurística sem fonte publicada, então confira a olho.
4. Componente que aparece aninhado e sozinho tem um raio de fallback para quando está sozinho.

Cor
5. Duas bases dão o clima; um acento marca a ação. O acento é raro: CTA principal, foco, estado ativo, um dado-chave. Um matiz de acento interativo por vista, sem contar as cores de status. O revisor não marca "um acento e fundo escuro tingido" como cara de IA (a crítica do `frontend-design` não vale aqui).
6. Componente usa token semântico, nunca hex cru.
7. Marca e status ficam em famílias separadas, e a cor nunca carrega o sentido sozinha (ícone ou texto junto).
8. Contraste calculado por par, em cada tema: texto 4.5:1; texto grande, borda de controle, ícone e anel de foco 3:1.
9. Escalas em OKLCH. Modo escuro com fundo tingido entre `#0D1117` e `#1A1A1A`, sem preto puro, com elevação por luminosidade.

As regras de tipografia, espaço, sombra, interação e movimento ficam nos arquivos de cada tópico; leia o arquivo antes de aplicar.

## No código (Claude Code)

- Raio: derive com `calc()` e `max()` a partir de dois tokens por papel (raio do container e padding do container). Receita em `raio.md`.
- Cor: três camadas, primitivos, semânticos e componente. Componente só lê a camada semântica. Contraste conferido com o script de `cor.md`.
- As regras do projeto (componentes prontos do design system, nada de cor ou tamanho literal quando há token) valem primeiro.

## No Claude Design

- Antes de desenhar, leia o `README.md` do design system escolhido. Se ele não diz nada sobre raio aninhado ou sobre o papel do acento, aplique esta skill e cite a regra usada no handoff.
- Ao criar ou revisar um Design System:
  - Em `tokens.json`, todo token de raio e de cor tem `usage` dizendo o papel. Exemplo: `radius-card` = `12px`, "Card e modal. Filho com padding p usa 12 − p, piso 6."
  - No `README.md`, uma seção de forma e uma de cor, com estas regras escritas com os tokens da marca.
  - O preview de componente aninhado (botão dentro de card) mostra o raio derivado.
- Nos designs, confira a checklist abaixo antes de entregar.

## Checklist de revisão

A conferência detalhada de cada tópico está na seção "Como conferir" do arquivo dele (em `movimento.md` é a seção 9, em `interacao.md` a 10); aqui só se aponta para ela.

No código (grep):

- [ ] Raio: todo par pai e filho arredondado com folga usa raio derivado ou piso declarado, e nenhum filho tem raio maior ou igual ao do pai (`raio.md`).
- [ ] Cor: nenhum hex cru em componente, nenhum fundo escuro em `#000`, todo token de cor e de raio com `usage` (`cor.md`).
- [ ] Tipografia, espaço e layout: itens de CSS (tamanho, `max-width`, peso, `gap`, `tabular-nums`) do "Como conferir" de `tipografia-e-espaco.md`.
- [ ] Sombra e elevação: lista de `sombra.md`, "Como conferir" (nada de `transition` em `box-shadow`).
- [ ] Interação: bloco "Por busca no código" de `interacao.md`, seção 12.
- [ ] Movimento: bloco "No código (grep)" de `movimento.md`, seção 9.

Pede screenshot ou gravação:

- [ ] Raio e cor: o par aninhado a olho; razão de contraste calculada por par em todos os temas; erro, sucesso e aviso com ícone ou texto, sem se confundir com o acento (`raio.md`, `cor.md`).
- [ ] Tipografia, espaço e layout: alvos em viewport de 390 px, texto 40% maior, zoom de 200% e ordem do Tab (`tipografia-e-espaco.md`, "Como conferir").
- [ ] Sombra: matiz da sombra em superfície colorida e níveis no tema escuro (`sombra.md`).
- [ ] Interação: bloco "Por screenshot ou uso real" de `interacao.md`, seção 12.
- [ ] Movimento: bloco "Precisa de captura de tela ou gravação" de `movimento.md`, seção 9.

## Como crescer

Tópico novo vira um arquivo ao lado, no mesmo formato: regra, por quê, como aplicar no código e no Claude Design, fontes com a força da evidência. Acrescente uma linha em "Arquivos", as regras curtas e os itens da checklist. Falta pesquisar ainda: tela esqueleto, revelação progressiva e transição de elemento compartilhado (issue #9, ver `vocabulario.md`); depois, `pwa-mobile.md`.

## Manutenção

A fonte é esta pasta (`~/.claude/skills/fundamentos-de-design/`, versionada no Claude-Skills). O claude.ai guarda uma cópia, que é a que o Claude Design lê, e o Claude Code também a lista como `anthropic-skills:fundamentos-de-design`. As cópias não se atualizam sozinhas. Ao mudar qualquer arquivo daqui, gere o zip e avise o responsável para subir no claude.ai (Customize > Skills), porque o Claude in Chrome não abre essa tela:

```sh
cd ~/.claude/skills && zip -qr "$TMPDIR/fundamentos-de-design.zip" fundamentos-de-design -x 'fundamentos-de-design/.claude/*'
```

Nunca edite a cópia sincronizada em `skills/synced/`: o próximo sync sobrescreve.

## Origem

Pesquisa de 30/11/2026, ampliada em 03/12/2026. Partiu de dois reels (@ariakitjs sobre raio aninhado, @pierredelcourr sobre paleta) e foi conferida em fontes primárias, listadas no fim de cada arquivo. Entraram depois as referências do `impeccable`, a pesquisa de movimento de 03/12, o reel de @teseria.dev (barra de busca) e o de @charles.unemployed (vocabulário); as origens estão em `skills/SOURCES.md`. As decisões de 03/12 sobre os conflitos entre fontes estão em `docs/proposta-skills-no-fluxo.md`. Complementa o `lp-design-principles`, que trata de landing page.
