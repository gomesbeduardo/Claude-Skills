# Sombra e elevação

Legenda da força: **norma** (especificação ou norma de fornecedor), **prática** (design systems e autores convergem), **opinião** (um autor, com discordância possível). Cada regra diz a fonte e se ela foi aberta na pesquisa.

O design system do projeto manda: se ele já define tokens de sombra (`shadow-sm`, `elevation-2`), use-os e só aplique este arquivo ao que ficou em aberto. Para tempo e curva de qualquer transição, veja `movimento.md`. Para a superfície no modo escuro, veja também `cor.md`.

## 1. Níveis de elevação

**Regra.** Tenha poucos níveis, com um token por nível (por exemplo, repouso, card elevado, menu e popover, modal). Quanto mais alto o nível, maior o deslocamento e o desfoque da sombra, e menor a opacidade de cada camada. Dê a cada nível um uso fixo: o mesmo tipo de elemento usa sempre o mesmo nível.

**Por quê.** A sombra comunica a distância entre o elemento e o fundo. Um elemento mais alto projeta uma sombra mais afastada, mais difusa e mais fraca. Sombra usada sem papel (card com sombra forte só por enfeite) tira o sentido do nível e compete com o acento. Use profundidade só quando ela esclarece estado ou hierarquia (`layout.md` do `impeccable`, lido).

Fontes: Josh Comeau, *Designing Beautiful Shadows* (https://www.joshwcomeau.com/css/designing-shadows/, citada pela pesquisa de 30/11, regra 19; opinião de autor com prática convergente); `impeccable` `layout.md` (lido).

## 2. Como construir a sombra

1. **Uma fonte de luz.** Todas as sombras da interface caem na mesma direção, normalmente para baixo (deslocamento em `y`, `x` zero ou pequeno). Sombra que muda de direção entre componentes quebra a ilusão. Fonte: Comeau. Força: prática.
2. **Sombras em camadas.** Empilhe de 2 a 5 `box-shadow` em vez de uma só grande. Em cada camada, o deslocamento e o desfoque dobram em relação à anterior, e o alfa é baixo. O resultado fica mais suave e mais próximo de uma sombra real. Exemplo de nível médio:

   ```css
   --shadow-md:
     0 1px 1px  hsl(var(--sombra) / 0.10),
     0 2px 2px  hsl(var(--sombra) / 0.10),
     0 4px 4px  hsl(var(--sombra) / 0.10),
     0 8px 8px  hsl(var(--sombra) / 0.10);
   ```

   Os valores são ponto de partida (heurística): ajuste a olho e diga o valor final. Fonte: Comeau. Força: prática.
3. **Sombra tingida do matiz do fundo.** Em vez de preto com alfa, use uma cor escura do mesmo matiz do fundo (`--sombra` acima). A sombra preta suja a superfície colorida e parece cinza. Fonte: Comeau. Força: opinião.
4. **Anel de 1 px na sombra, em vez de borda, quando a superfície cai sobre fundos variados.** Exemplo: `box-shadow: 0 0 0 1px hsl(var(--sombra) / 0.08), ...`. O anel segue o raio e não ocupa espaço no layout. Há discordância: Carta e Fluent preferem borda de verdade; se o projeto usa borda, mantenha a borda. Fonte: opinião (pesquisa de 30/11, regra 21). Força: opinião.
5. **Contorno interno de 1 px em imagens.** `outline: 1px solid rgba(0, 0, 0, 0.1); outline-offset: -1px`, para a imagem de borda clara não sumir no fundo. Fonte: Jakub (https://jakub.kr/writing/details-that-make-interfaces-feel-better, citada, números a conferir na página). Força: opinião.

Em foco, não use sombra como único indicador: o anel de foco é contorno de 2 a 3 px em `:focus-visible` e passa 3:1 de contraste (veja `raio.md` e `cor.md`).

## 3. Modo escuro

**Regra.** No escuro, a sombra quase não aparece sobre fundo escuro. Mostre a elevação com uma superfície mais clara: quanto mais alto o nível, mais claro o fundo do elemento. A sombra pode continuar como reforço fraco, mas não é ela que diz a altura.

**Por quê.** O Material 2 especifica a elevação no escuro como uma sobreposição de branco sobre a superfície, de 5% a 1 dp até 16% a 24 dp. O Material 3 faz a mesma coisa com tons de superfície em vez de porcentagens. É norma de fornecedor, não de W3C. O fundo escuro continua tingido, entre `#0D1117` e `#1A1A1A` e nunca preto puro (decisão de 03/12; veja `cor.md`), então há espaço para clarear os níveis acima dele.

**Como aplicar.** Defina os tokens de superfície por nível (`surface-1`, `surface-2`, `surface-3`) com luminosidade crescente no tema escuro, e deixe o token de sombra mais fraco no escuro que no claro. Confira o contraste de texto sobre cada nível (4,5:1), porque a superfície mais clara reduz a margem do texto.

Fontes: Material 2, elevação no tema escuro (citada pela pesquisa de 30/11, regra 23, a página não foi aberta nesta tarefa); Material 3, tons de superfície (citada); faixa do fundo escuro, pesquisa de 03/12 (A4 e A5).

## 4. Movimento: nunca anime o valor da sombra

**Regra.** Não anime `box-shadow`, nem valores de blur e de `backdrop-filter`. Para uma sombra que muda entre dois estados (card que sobe no hover, botão que afunda ao toque), deixe a sombra do estado final num pseudo-elemento (`::after`) que cobre o elemento, com `opacity: 0` no repouso, e anime só a `opacity` dele para 1. A sombra do estado inicial fica no próprio elemento. O resultado é um cruzamento entre dois estados prontos.

```css
.card {
  position: relative;
  box-shadow: var(--shadow-sm);
}
.card::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  box-shadow: var(--shadow-lg);
  opacity: 0;
  transition: opacity 150ms ease-out;
  pointer-events: none;
}
@media (hover: hover) {
  .card:hover::after { opacity: 1; }
}
```

**Por quê.** Animar o valor de `box-shadow` refaz a pintura a cada quadro, e uma sombra em camadas (seção 2) multiplica esse custo. A opacidade de um elemento já pintado é composta pela GPU. A decisão de 03/12 (conflito 1) permite sombra, blur e `clip-path` parados em um elemento isolado, desde que o que anima seja só opacidade ou posição. Nenhum design system estudado restringe tudo a `transform` e `opacity` (Fluent anima cor e borda; shadcn e Bootstrap 5 usam `transition: all`), então esta regra vem da decisão do responsável, não de convenção do mercado.

Para duração, curva e movimento reduzido da transição acima, siga `movimento.md`. Em ação frequente, 50 a 150 ms só de cor ou opacidade; ação pelo teclado, sem animação.

Fontes: decisão de 03/12 (documento `proposta-skills-no-fluxo.md`, conflito 1, aprovada pelo responsável); pesquisa de 30/11, regra 18 ("não animar sombra em camadas", prática convergente); pesquisa de 03/12 (A5, sobre o que os design systems animam).

## Como conferir

- [ ] Cada nível de elevação tem um token e um uso fixo; o mesmo tipo de elemento usa sempre o mesmo nível.
- [ ] Todas as sombras caem na mesma direção.
- [ ] Sombra de nível alto tem mais deslocamento e desfoque e menos opacidade por camada que a de nível baixo.
- [ ] A sombra usa o matiz do fundo, não preto com alfa (a olho, em superfície colorida).
- [ ] No tema escuro, nível mais alto tem superfície mais clara; o contraste de texto sobre cada nível passa de 4,5:1.
- [ ] Nenhuma `transition` ou `animation` toca `box-shadow`, `filter` ou `backdrop-filter` (busca no CSS por `transition: all` e por `box-shadow` dentro de `transition`).
- [ ] A mudança de sombra no hover ou no toque cruza duas camadas por `opacity`, e o hover fica dentro de `@media (hover: hover)`.
