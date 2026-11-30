# Raio de cantos aninhados

Legenda da força: **norma** (especificação ou API de plataforma), **prática** (vários design systems ou autores convergem), **heurística** (opinião de designer, sem fonte publicada).

## 1. A regra

Raio interno = raio externo − borda − padding. Use o resultado no elemento de dentro.

Exemplos (do reel da Ariakit, card com botão dentro):

| externo | borda | padding | interno |
|---|---|---|---|
| 12 | 0 | 4 | 8 |
| 20 | 0 | 4 | 16 |
| 12 | 1 | 4 | 7 |
| 12 | 1 | 11 | 0 (a conta quebra, ver seção 3) |

Força: **norma**. A Apple chama isso de concentricidade e define o raio do filho como o do pai menos o padding (WWDC25, sessão 356). Cloud Four e o artigo do DEV chegam à mesma conta.

## 2. Por quê

- **Geometria.** Cada canto é um arco de círculo. Dois arcos mantêm a mesma distância entre si só quando partilham o centro. O centro do arco externo fica a R da borda; o do interno fica a r + folga da mesma borda. Centros iguais dão r = R − folga.
- **Raio repetido engorda o canto.** Com o mesmo raio no pai e no filho, a folga vale o padding nas laterais e cresce na diagonal do canto. O olho lê essa variação como erro de montagem. A Apple descreve o defeito como canto "pinçado" ou "alargado" (WWDC25, sessão 356). Um designer da Mozilla corrigiu o mesmo problema nos cantos de janela do Firefox no macOS (bug 2053333, Firefox 155).
- **Percepção.** Folga constante faz o par ler como um objeto só, pelos princípios de região comum, paralelismo e proximidade da Gestalt (Palmer 1992; revisão de Wagemans et al. 2012). Nenhum estudo testou retângulos arredondados aninhados especificamente, então a ligação entre Gestalt e esta regra é inferência.
- **Filosofia.** As formas aninhadas devem parecer feitas uma para a outra. A Apple fala em "geometria silenciosa" e em ajustar a olho quando a conta não basta. Use a fórmula como ponto de partida e corrija no olho os casos da seção 3.

## 3. Quando a conta não serve

A folga cresce e a conta chega a 0 ou abaixo. O filho fica quadrado dentro de um pai redondo e o resultado parece errado.

O que as fontes fazem:

- **CSS hoje:** `max(0px, …)` evita valor negativo, que o navegador descarta sem avisar. O piso 0 é o padrão sugerido por Tab Atkins na discussão do CSSWG (issue 7707). Força: **prática**.
- **Apple:** o piso é um parâmetro por componente, `.concentric(minimum: 24)`. Sem `minimum`, o canto vira quadrado quando não consegue partilhar o centro. Componentes usados aninhados e sozinhos ganham um raio de fallback. Força: **norma** (API).
- **Reel da Ariakit:** uma curva em três trechos, que tomamos como ponto de partida. Força: **heurística**. Os números não têm fonte publicada, e a pesquisa não achou nada da Ariakit, de outros autores ou de design systems com eles.
  1. Concêntrico enquanto R − folga ≥ R/2.
  2. Piso em R/2 (metade do raio externo).
  3. A partir de folga ≈ 1,25R, o raio sobe em linha reta até o raio próprio do filho, alcançado com folga = 2R. Pontos lidos no gráfico do vídeo (R = 12, raio próprio 12): folga 16 dá 7, 19 dá 9, 23 dá 11, 24 dá 12. A fala não dá o 1,25R; ele vem do gráfico.
  O motivo dado no vídeo: a subtração só funciona para padding pequeno; com a folga grande, pai e filho deixam de ser lidos como par, e o filho vira um objeto independente.

Fórmula completa, com d = borda + padding, R = raio do pai e p = raio próprio do filho:

| trecho | raio do filho |
|---|---|
| d ≤ R/2 | R − d (concêntrico) |
| R/2 < d ≤ 1,25R | R/2 (piso) |
| 1,25R < d < 2R | R/2 + (p − R/2) · (d − 1,25R) / 0,75R |
| d ≥ 2R | p |

No trecho do piso, o canto fica mais largo que a lateral de propósito. Não "corrija" isso de volta para a subtração.

Como decidir:

1. Folga pequena (até R/2): concêntrico.
2. Folga média: piso. Use R/2 se o sistema não definir outro valor e diga que é heurística.
3. Folga grande (≥ 2R): o filho usa o raio próprio do componente.
4. No meio do caminho, confira a olho. Se o sistema for de código, prefira o piso a uma interpolação que ninguém vai entender.

## 4. Receitas em CSS

Tokens por papel, não um token de "raio interno" fixo: o raio interno é derivado.

```css
.card {
  --card-r: 12px;
  --card-pad: 4px;
  --card-bw: 1px;
  border: var(--card-bw) solid var(--border);
  border-radius: var(--card-r);
  padding: var(--card-pad);
}

/* concêntrico com piso em metade do raio externo */
.card > .inner {
  border-radius: max(
    calc(var(--card-r) / 2),
    calc(var(--card-r) - var(--card-bw) - var(--card-pad))
  );
}
```

- Use `0px`, nunca `0` sem unidade, dentro de `max()` e `calc()`.
- Padding diferente na horizontal e na vertical: raio elíptico com a barra, `border-radius: calc(R − padX) / calc(R − padY)` (cada lado dentro de `max()`).
- Vários níveis: subtraia a folga de cada nível, acumulada.
- Se o pai tem `overflow: hidden` ou `clip` e o filho encosta nele, o recorte usa a curva interna do pai e o raio do filho nem aparece. Com folga, o filho precisa do raio próprio derivado.
- Quando os raios somados passam do tamanho do lado, o navegador reduz todos os cantos na mesma proporção, e a conta do filho deixa de bater. Confira em elemento pequeno.
- Truque `overflow: clip` com `overflow-clip-margin: content-box` no pai: só funciona por inteiro no Chrome. Não use como base.
- Proposta de CSS nativo (`match-nearest-parent`, issue 7707 do CSSWG): aberta desde 2022, sem especificação. Não conte com ela.

## 5. Casos especiais

- **Pílula:** raio = metade da altura (`999px` no CSS). Pílula dentro de pílula fica concêntrica sozinha.
- **Imagem dentro de card:** encostada na borda, deixe o card recortar. Com folga, raio = R − folga.
- **Anel de foco com afastamento:** raio do anel = raio do elemento + afastamento. O `outline` do CSS segue a curva do `border-radius` (CSS UI 4). Um anel desenhado com `box-shadow` ou com pseudo-elemento precisa da conta à mão.
- **Squircle (cantos contínuos):** a Apple usa curvatura contínua, sem o salto de curvatura onde o arco encontra a reta. No Figma, suavização de 60% fica perto do formato do iOS. No CSS, `corner-shape: squircle` ou `superellipse(k)` existe só no Chrome e no Edge (a partir da versão 139); Firefox e Safari não lançaram até a última checagem (março de 2026). Use dentro de `@supports (corner-shape: squircle)` com `border-radius` comum como base. A fórmula R − folga é exata só para arco de círculo; com squircle ela é uma aproximação que funciona bem na prática (sem fonte que meça).
- **Escala de raio:** o shadcn deriva a escala por multiplicação (`--radius-sm: calc(var(--radius) * 0.6)`), o Radix por um fator global. Nenhum dos dois resolve o aninhamento sozinho; a regra deste arquivo continua necessária. A American Express lista como erro aumentar o raio de superfícies aninhadas.

## 6. No Claude Design

- `tokens.json`: um token de raio por papel, com `usage` dizendo a regra. Exemplo:
  `{"name": "radius-card", "value": "12px", "usage": "Card e modal. Filho com padding p usa 12 − p, piso 6. Botão sozinho usa radius-control."}`
- `README.md` do sistema: seção de forma com a regra da seção 1, o piso escolhido e o raio de fallback de cada componente.
- Design com card e botão: meça a folga e aplique a conta antes de entregar. Se o design system manda o mesmo raio para tudo, siga o sistema e aponte a regra no handoff.

## 7. Fontes

- Apple, WWDC25 sessão 356, "Get to know the new design system": https://developer.apple.com/videos/play/wwdc2025/356/
- Apple, `ConcentricRectangle`: https://developer.apple.com/documentation/swiftui/concentricrectangle
- Nil Coalescing, uso de `ConcentricRectangle` e `.concentric(minimum:)`: https://nilcoalescing.com/blog/ConcentricRectangleInSwiftUI
- Fórum da Apple, canto concêntrico que vira quadrado: https://developer.apple.com/forums/thread/794685
- Cloud Four, a conta do raio aninhado: https://cloudfour.com/thinks/the-math-behind-nesting-rounded-corners/
- DEV (sgbp), regra concêntrica com borda, `max()` e raio elíptico: https://dev.to/sgbp/the-concentric-border-radius-rule-why-nested-rounded-corners-look-slightly-wrong-3hog
- CSSWG issue 7707 (`match-nearest-parent`, piso 0): https://github.com/w3c/csswg-drafts/issues/7707
- Mozilla bug 2053333: https://bugzilla.mozilla.org/show_bug.cgi?id=2053333
- nerdy.dev, `overflow-clip-margin`: https://nerdy.dev/perfect-nested-radius-with-overflow-clip-margin
- CSS UI 4, `outline` e `outline-offset`: https://www.w3.org/TR/css-ui-4/#outline-offset
- Smashing Magazine, `corner-shape` (março de 2026): https://www.smashingmagazine.com/2026/03/beyond-border-radius-css-corner-shape-property-ui/
- caniuse, `corner-shape: squircle`: https://caniuse.com/mdn-css_properties_corner-shape_squircle
- Figma, squircles: https://www.figma.com/blog/desperately-seeking-squircles/
- shadcn/ui, tema: https://ui.shadcn.com/docs/theming
- Radix Themes, raio: https://www.radix-ui.com/themes/docs/theme/radius
- Laws of UX, região comum: https://lawsofux.com/law-of-common-region/
- Wagemans et al. 2012, revisão da Gestalt: https://ruccs.sas.rutgers.edu/images/archive/personal-manish-singh/papers/Wagemans_etal_2012_I.pdf
- Reel da Ariakit (@ariakitjs): https://www.instagram.com/reel/DgVq7kDSK1N/

Não verificado: orientação do Material 3 sobre aninhamento, página da HIG da Apple, Fluent, Carbon e Polaris, estado do `corner-shape` depois de março de 2026.
