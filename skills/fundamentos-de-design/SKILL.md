---
name: fundamentos-de-design
description: Use ao criar, revisar ou auditar qualquer tela, componente, design do Claude Design ou design system, em projeto atual ou novo. Cobre raio de cantos aninhados (raio concêntrico, piso, pílula, squircle, anel de foco) e cor (duas bases e um acento, papéis e tokens, contraste WCAG, modo escuro, status), com a regra, o motivo e a fonte de cada uma.
---

# Fundamentos de design

Regras de base de UI que valem em qualquer projeto e em qualquer superfície (código no Claude Code, design e design system no Claude Design). Cada regra traz o motivo e a fonte, e diz se é norma, prática convergente de design systems ou heurística de designer, para você saber quanto peso dar a ela.

## Precedência

1. O design system do projeto manda (tokens, componentes, README). Esta skill não cria cor nem raio fora dele. Ela decide o que o sistema deixou em aberto e aponta onde o sistema quebra uma regra: diga ao responsável qual regra, com o exemplo da tela.
2. Norma de acessibilidade (WCAG 2.2) passa por cima de gosto e de marca.
3. Heurística marcada como tal pode ser ajustada a olho. Quando ajustar, diga o valor usado e por quê.

## Arquivos

- `raio.md`: elemento arredondado dentro de outro (botão em card, imagem em card, input em barra, card em modal), escala de raio, pílula, squircle, anel de foco.
- `cor.md`: montar ou revisar paleta, onde o acento pode aparecer, tokens semânticos, contraste, modo escuro, cor de status, daltonismo.

Leia o arquivo do tópico antes de aplicar a regra pela primeira vez na tarefa.

## Regras curtas

Raio
1. Raio interno = raio externo − borda − padding. Os dois arcos partilham o centro e a folga fica igual em toda a volta.
2. Com folga entre pai e filho, o filho nunca repete o raio do pai: o canto engorda e o par deixa de parecer um objeto só.
3. Quando a conta chega perto de 0, use um piso. Quando o filho fica longe da borda, ele volta ao raio próprio. Ponto de partida: piso de metade do raio externo; raio próprio a partir de folga igual a 2× o raio externo. Essa é uma heurística sem fonte publicada, então confira a olho.
4. Componente que aparece aninhado e sozinho tem um raio de fallback para quando está sozinho.

Cor
5. Duas bases dão o clima; um acento marca a ação. O acento é raro: CTA principal, foco, estado ativo, um dado-chave. Um acento por vista.
6. Componente usa token semântico, nunca hex cru.
7. Marca e status ficam em famílias separadas, e a cor nunca carrega o sentido sozinha (ícone ou texto junto).
8. Contraste calculado por par, em cada tema: texto 4.5:1; texto grande, borda de controle, ícone e anel de foco 3:1.
9. Escalas em OKLCH. Modo escuro sem preto puro, com elevação por luminosidade.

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

- [ ] Todo par pai e filho arredondado com folga usa raio derivado ou um piso declarado.
- [ ] Nenhum filho tem raio maior ou igual ao do pai quando há folga entre eles.
- [ ] O acento aparece em um papel de destaque por vista e não está em texto corrido nem em superfície grande.
- [ ] Cada par texto e fundo, e elemento e fundo, tem a razão de contraste calculada em todos os temas.
- [ ] Erro, sucesso e aviso não se confundem com o acento e têm ícone ou texto.
- [ ] Todo token de cor e de raio tem `usage`.

## Como crescer

Tópico novo (tipografia, espaçamento, elevação, movimento) vira um arquivo ao lado, no mesmo formato: regra, por quê, como aplicar no código e no Claude Design, fontes com a força da evidência. Acrescente uma linha em "Arquivos", as regras curtas e os itens da checklist.

## Manutenção

A fonte é esta pasta (`~/.claude/skills/fundamentos-de-design/`, versionada no Claude-Skills). O claude.ai guarda uma cópia, que é a que o Claude Design lê, e o Claude Code também a lista como `anthropic-skills:fundamentos-de-design`. As cópias não se atualizam sozinhas. Ao mudar qualquer arquivo daqui, gere o zip e avise o responsável para subir no claude.ai (Customize > Skills), porque o Claude in Chrome não abre essa tela:

```sh
cd ~/.claude/skills && zip -qr "$TMPDIR/fundamentos-de-design.zip" fundamentos-de-design -x 'fundamentos-de-design/.claude/*'
```

Nunca edite a cópia sincronizada em `skills/synced/`: o próximo sync sobrescreve.

## Origem

Pesquisa de 30/11/2026. Partiu de dois reels (@ariakitjs sobre raio aninhado, @pierredelcourr sobre paleta) e foi conferida em fontes primárias, listadas no fim de cada arquivo. Complementa o `lp-design-principles`, que trata de landing page.
