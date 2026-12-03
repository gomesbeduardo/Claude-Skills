# Tipografia, espaço e layout

Legenda da força: **norma** (WCAG ou especificação), **forte** (pesquisa replicada), **prática** (design systems convergem), **opinião** (um autor ou designer), **heurística** (regra de ofício sem fonte primária; ajuste a olho e diga o valor usado). A coluna "fonte" de cada regra diz de onde veio e se a fonte foi aberta na pesquisa ou citada de segunda mão.

Onde este arquivo e o design system do projeto divergem, o sistema manda (ver Precedência no `SKILL.md`). Norma de acessibilidade passa por cima dos dois.

## 1. Alvo de toque

**Regra.** A área que responde ao toque tem 44 × 44 px ou mais no celular e no tablet. O desenho visível pode ser menor: um ícone de 20 px dentro de uma área de 44 px vale. Nunca fica abaixo de 24 × 24 px nem encostado em outro alvo. Ação principal, ação destrutiva e ação perto da borda da tela têm 48 px com folga entre os alvos.

**Por quê.**

- **WCAG 2.5.8 (AA, norma):** o piso legal é 24 × 24 px, ou 24 px de espaço livre ao redor de um alvo menor. O W3C escolheu 24 pela média de tamanhos nos sites existentes e porque cobre qualquer ponteiro, não porque seja confortável no dedo.
- **WCAG 2.5.5 (AAA, norma):** 44 × 44 px. É o valor que a Apple adota (44 pt no HIG) e o que o Primer usa em ponteiro grosso (`coarse`), com 16 px em ponteiro fino.
- **Microsoft:** 7,5 mm (cerca de 40 px), com tamanho maior para ação frequente, perto da borda ou de consequência alta.
- **Material (M2 e M3):** 48 dp.
- **Parhi et al. 2006 (pesquisa):** recomenda 9,2 a 9,6 mm de alvo para o toque com o polegar (a pesquisa registrou só esse valor, sem o detalhe do método).
- **Hoober (UXmatters, 2017, observação de uso):** 49% das pessoas seguram o celular com uma mão e 75% das interações usam um polegar; o centro da tela aceita 7 mm e os cantos pedem 12 mm, porque o polegar alcança mal e erra mais ali.
- **NN/g:** cerca de 1 cm de alvo e 2 mm entre alvos.

A decisão de 03/12 fixa o 44 como padrão do celular e o 48 como valor reforçado. O 24 fica como piso de norma, nunca como meta. Componentes de design system com botão menor que isso no desktop (Carbon xs com 24, shadcn com 36, Polaris com 28) estão corretos para ponteiro fino e precisam de área maior em `@media (pointer: coarse)`.

**Como aplicar.**

- Aumente a área de toque com padding ou com um pseudo-elemento transparente (`::after` com `inset: -8px`), sem mudar o desenho.
- Entre dois alvos, deixe folga. Linha de lista e item de menu sem zona morta pedem mais padding, não mais `gap` (Rauno, opinião).
- Nada importante só no hover. Hover só dentro de `@media (hover: hover)` (prática).

**Teste.** Abra a tela com viewport de 390 px, meça o `getBoundingClientRect()` de cada alvo interativo (a área clicável, não o ícone) e confira: largura e altura de pelo menos 44; nenhum abaixo de 24; nenhum par de alvos com retângulos que se tocam; ação principal, destrutiva e de borda com 48 e folga.

Fontes: [WCAG 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) (aberta na pesquisa), WCAG 2.5.5 (citada), Apple HIG 44 pt (citada de segunda mão, o texto da HIG não foi lido), Microsoft Learn (citada, pesquisa de 11/2026), Parhi 2006 (citada), Hoober 2017 (citada), Material 48 dp (citada), Primer coarse 44 (lida no código, pesquisa de 03/12), NN/g (citada).

## 2. Medida do texto

**Regra.** Linha de texto corrido entre 45 e 75 caracteres. Em texto longo, o alvo é 65 a 75. Use `max-width: 75ch` no contêiner do texto. Texto curto (legenda, rótulo, card) pode ficar abaixo de 45.

**Por quê.**

- **Bringhurst** (*The Elements of Typographic Style*): 45 a 75 caracteres, com 66 como linha ideal para uma coluna. Força: referência de ofício.
- **Butterick:** aceita de 45 a 90. **Baymard:** 50 a 60 funciona e até 75 é aceitável, com cerca de 70ch. **USWDS** é o único design system com token de medida (de 44 a 88 `ex`, base 64 `ex`). **WCAG 1.4.8 (AAA, norma):** no máximo 80 caracteres, e 40 em chinês, japonês e coreano.
- **Estudos de velocidade de leitura:** Dyson e Kipping (1998) acharam leitura mais rápida em linhas de cerca de 100 caracteres, com preferência das pessoas por cerca de 55. Shaikh e Chaparro (2005) acharam 95 caracteres como a mais rápida. Esses estudos mediram velocidade em tela, com texto curto e tarefa de leitura corrida; não mediram compreensão, nem leitura repetida, nem rolagem em celular.
- **Por que a faixa fica em 45–75.** Os mesmos estudos mostram que a linha mais rápida (95 a 100) não é a que as pessoas preferem (cerca de 55), e velocidade de leitura é uma só das medidas de conforto. As fontes de ofício (Bringhurst, Baymard) e a norma de acessibilidade (80) ficam abaixo de 90, então a faixa de 45 a 75 se mantém, com 65 a 75 como alvo em texto longo. O 65 a 75 é alvo, não piso: 45 a 65 serve para colunas estreitas e para o celular.

**Como aplicar.** `max-width: 75ch` no parágrafo ou no contêiner de artigo. Em coluna larga com várias colunas de texto, limite cada coluna. Quanto mais larga a linha, mais entrelinha (ver seção 3).

**Teste.** Em viewport de desktop, pegue um parágrafo de prosa real e conte os caracteres da linha mais longa: no máximo 75.

Fontes: Bringhurst (citada), [Butterick, Practical Typography](https://practicaltypography.com/line-length.html) (citada), Baymard (citada), Dyson e Kipping 1998 e Shaikh e Chaparro 2005 (citados), USWDS (lida no código, pesquisa de 03/12), WCAG 1.4.8 (citada).

## 3. Tipografia

### 3.1 Corpo e escala

1. **Corpo com piso de 16 px (1rem).** Texto de corpo na web fica em 1rem. Um papel denso (tabela, rodapé, metadado) pode descer, e quem desce diz o valor. Use `rem`, nunca `px` em texto, para respeitar a configuração de fonte do navegador. Fonte: `impeccable` `typeset.md` (lido). Força: prática.
2. **Escala por papel; mesmo papel, mesmo tamanho em toda tela.** Defina poucos papéis (título, subtítulo, corpo, rótulo, metadado, dado) com tokens que descrevem o uso, não o valor (`text-body`, não `text-16`). Dois papéis vizinhos não podem diferir tão pouco que a pessoa não os distinga. Fonte: `typeset.md` (lido). Força: prática.
3. **Altura de linha sem unidade.** Cerca de 1,5 no corpo e de 1,1 a 1,3 em títulos. Em medida larga, mais entrelinha; em texto claro sobre fundo escuro, um pouco mais de entrelinha e de espaçamento entre letras. Fontes: Comeau (CSS reset), `typeset.md` (lido). Força: prática.
4. **Tamanhos em `rem`, e `clamp()` com máximo de até 2,5 vezes o mínimo**, para o zoom de 200% continuar funcionando (WCAG 1.4.4). Força: norma.
5. **Campo de formulário com 16 px ou mais no celular** (o Safari do iOS dá zoom ao focar campo abaixo disso e quebra o layout), com `font: inherit` nos controles. Fontes: `typeset.md` e `harden.md` (lidos). Força: prática.

### 3.2 Parágrafos e peso

6. **Espaço entre parágrafos ou recuo na primeira linha, nunca os dois.** Os dois marcam o mesmo limite duas vezes. Fonte: Butterick, via `typeset.md` (lido). Força: opinião de ofício, com amplo consenso tipográfico.
7. **Nada de peso abaixo de 400 em corpo.** Pesos finos (200, 300) em tamanho pequeno perdem contraste efetivo, porque o traço fino sai mais claro que a cor do token. Se a identidade pede peso fino, use em título grande e confira o contraste com o peso real. Fonte: nenhuma primária nesta pesquisa; trate como heurística e confira o contraste calculado (WCAG 1.4.3).
8. **Nunca mude o peso da fonte no hover ou no selecionado.** O texto engorda, a largura muda e o layout vizinho pula. Para marcar estado, mude cor, fundo ou sublinhado. Se o peso precisa mudar, reserve a largura do peso maior (um pseudo-elemento invisível com o texto em negrito). Fonte: Rauno (https://interfaces.rauno.me). Força: opinião, sem discordância encontrada.
9. **Algarismos tabulares onde o número muda.** `font-variant-numeric: tabular-nums` em colunas de tabela, contadores, preços, cronômetros e qualquer número que atualiza, para o texto não tremer. Fontes: Jakub, Rauno, Vercel. Força: prática.
10. **Caracteres certos.** Reticências (`…`), aspas curvas e espaço não separável entre número e unidade (`10 kg`). Fonte: Vercel Web Interface Guidelines (https://github.com/vercel-labs/web-interface-guidelines). Força: opinião.
11. **Quebra de linha.** `text-wrap: balance` em títulos e `pretty` em parágrafos, sem aplicar em `*`. Evite `balance` em caixa com fundo ou borda. Fonte: Chrome for Developers (guia de tipografia, citado). Força: prática.

### 3.3 Entrega das fontes

12. **Carregue só as famílias e os pesos que a interface usa.** Cada arquivo a mais é carga que ninguém vê. Fonte: `typeset.md` (lido), que cita web.dev. Força: prática.
13. **Fallback com métrica compatível**, ajustado com `size-adjust`, `ascent-override`, `descent-override` e `line-gap-override`, para a troca da fonte não deslocar o layout (CLS). Fonte: `typeset.md` (lido), web.dev (citada, não aberta).
14. **Sem texto invisível.** Use `font-display: swap` (ou `optional` para fonte decorativa) para o texto aparecer na fonte do sistema enquanto a fonte web carrega. Fonte: `typeset.md` (lido), web.dev (citada, não aberta).

## 4. Espaço

1. **Base 4, com meio passo de 2 px.** A escala de espaçamento é fechada, de 8 a 10 valores (por exemplo 2, 4, 8, 12, 16, 24, 32, 48, 64), sem `px` avulso. A base de 4 dá os passos do meio que uma escala só de 8 perde. Convergem na base 4: Polaris, Radix, Fluent, Atlassian e Carbon (lidos no código, pesquisa de 03/12). A exceção é o GOV.UK, que usa base 5. Se o projeto já usa 8 ou 5, o sistema do projeto vence. Fontes: pesquisa de 03/12 (A5), `layout.md` (lido). Força: prática.
2. **Proximidade: espaço dentro do grupo menor que entre grupos.** O rótulo fica mais perto do próprio campo que do campo de cima. Dentro de um card o espaçamento é menor que entre cards. Fonte: princípio de proximidade da Gestalt; NN/g para rótulos de formulário (https://www.nngroup.com/articles/web-form-design/). Força: prática convergente.
3. **Mais espaço acima do título que abaixo.** O título pertence ao bloco que ele abre, então a folga de cima separa do bloco anterior e a de baixo o prende ao seu texto. Aplicação direta da proximidade (regra 2); nenhuma fonte trata só do título, então trate o valor como heurística (por exemplo, 2 vezes a folga de baixo).
4. **`gap` entre irmãos.** Em flex e grid, o ritmo entre irmãos vem do `gap` do pai, não da margem de cada filho: um único valor, sem margem do último item e sem colapso de margens. Fonte: `layout.md` (lido). Força: prática.
5. **Padding óptico, só depois de olhar o resultado.** O lado do ícone usa 2 a 4 px a menos que o lado do texto. Fonte: Jakub (https://jakub.kr/writing/details-that-make-interfaces-feel-better). Força: opinião.
6. **`text-box: trim-both cap alphabetic`** faz o padding de botão e selo parecer igual em cima e embaixo. Chrome e Edge 133 e Safari 18.2; Firefox incerto, então use `@supports`. Fonte: https://developer.chrome.com/blog/css-text-box-trim. Força: norma de navegador, suporte parcial.

## 5. Layout

1. **A ordem do DOM e do foco é a ordem visual.** Tab, leitor de tela e olho percorrem a tela na mesma sequência. Não reordene com `order`, `flex-direction: row-reverse` ou posicionamento absoluto sem mover o DOM. Fontes: WCAG 1.3.2 (sequência com significado) e 2.4.3 (ordem do foco), ambas norma; `layout.md` (lido).
2. **Folga de 30 a 40% para tradução.** Botão, rótulo e coluna aguentam texto até 40% maior (o alemão é o caso típico). Teste com a língua mais longa. Fonte: `harden.md` (lido). Força: prática.
3. **Propriedades lógicas.** `margin-inline-start`, `padding-block`, `inset-inline-end` no lugar de `left` e `right`, para a interface espelhar em idiomas da direita para a esquerda. Fonte: `harden.md` (lido). Força: prática.
4. **Zoom de 200% e fonte maior.** Nada corta, sobrepõe ou perde função com o texto em 200% (WCAG 1.4.4) e com a fonte do navegador aumentada. Contêineres crescem com o texto. Fonte: WCAG 1.4.4 (norma), `harden.md` (lido).
5. **Texto longo e vazio.** Trunque ou quebre, com `min-width: 0` no filho de flex. Teste texto curto, médio e muito longo. O estado vazio convida a criar o primeiro item. Fonte: prática convergente (pesquisa de 30/11).
6. **Reserve o espaço antes de carregar.** `aspect-ratio` ou largura e altura em imagem e vídeo, `display: block; max-width: 100%` na imagem, `scrollbar-gutter: stable` no contêiner que rola. CLS bom até 0,1. Fontes: web.dev CLS (https://web.dev/articles/cls), MDN (`scrollbar-gutter`, Baseline 2024). Força: norma.
7. **Áreas seguras e modal.** `env(safe-area-inset-*)` nas bordas fixas e `overscroll-behavior: contain` em modal. Cabeçalho fixo não cobre o foco: `scroll-padding-top` (WCAG 2.4.11). Força: prática e norma.

## Como conferir

- [ ] Todo alvo interativo mede 44 × 44 px ou mais em viewport de 390 px (área clicável), nenhum abaixo de 24, nenhum encostado em outro; ação principal, destrutiva e de borda com 48 e folga.
- [ ] A linha mais longa de texto corrido tem no máximo 75 caracteres (`max-width: 75ch`); texto longo mira 65 a 75.
- [ ] Corpo com 16 px ou mais em `rem`; campos com 16 px ou mais; nada de peso abaixo de 400 em corpo.
- [ ] Cada papel tipográfico tem um tamanho só em todas as telas; os papéis vizinhos se distinguem.
- [ ] Parágrafos separados por espaço ou por recuo, não pelos dois.
- [ ] Nenhum estado de hover ou seleção muda o peso da fonte; número que muda usa `tabular-nums`.
- [ ] Só os pesos usados são carregados, há fallback com métrica compatível e `font-display` definido.
- [ ] Todo espaçamento vem da escala de base 4; irmãos usam `gap`; o espaço acima do título é maior que abaixo.
- [ ] Tab percorre a tela na ordem visual (testar com o teclado).
- [ ] Com texto 40% maior, com zoom de 200% e em idioma da direita para a esquerda, nada corta nem se sobrepõe.
