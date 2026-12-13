# Movimento: quanto, quando e com que curva animar

Legenda da força: **norma** (WCAG ou especificação), **forte** (pesquisa replicada), **prática** (design systems convergem), **fraca** (estudo isolado ou efeito pequeno), **folclore** (regra de ofício sem fonte).

Os números abaixo são o padrão da skill. Onde o design system do projeto tem tokens de duração e curva, os tokens mandam, e o que passar de 500 ms ou animar valor proibido vira apontamento ao responsável.

## 1. Se deve animar: o teste e a frequência

**1.1 Teste de Atlassian.** Se tirar a animação não perde informação, não anima. Movimento serve a feedback, estado ou continuidade espacial (de onde o elemento veio, para onde foi). Enfeite sem função cai fora. Fonte: Atlassian Design System, motion. Força: **prática**. Apoio: Tversky 2002 mostra que animação raramente supera o estático equivalente, a menos que seja lenta e clara o bastante para ser seguida. Força: **fraca a moderada**.

**1.2 Duração e quantidade por frequência.** Quanto mais vezes a pessoa dispara a ação, menos animação ela leva.

| Tipo de ação | O que animar |
|---|---|
| Frequente (hover, clique em botão, toggle, item de lista) | só cor ou opacidade, 50 a 150 ms, mais a pressão (1.2a) |
| Disparada pelo teclado | nada (ver 1.3) |
| Rotina com mudança de estado (dropdown, tooltip, expansão pequena) | 200 a 300 ms |
| Rara ou importante (modal, folha, troca de tela, onboarding) | 200 a 300 ms, e 400 a 500 ms só em tela inteira ou deslocamento grande |

**1.2a Pressão no padrão iOS.** Botão, chip, linha e cartão tocáveis respondem à pressão com escala de 0,96 a 0,98 e um leve escurecimento de cor ou opacidade, no toque e no mouse. A resposta aparece na hora em que o dedo ou o botão do mouse desce (até 100 ms) e volta em cerca de 150 ms com curva que desacelera ao soltar. Não há atraso nem quique. Com movimento reduzido, a escala sai e o escurecimento fica. Ativação pelo teclado não escala. Motivo: a pressão confirma o toque antes do resultado da ação, como nos controles do iOS. Decisão do responsável em 03/12, que amplia a linha "frequente" da tabela acima. Fontes: Apple WWDC18, "Designing Fluid Interfaces" (destacar no toque, confirmar ao soltar); Emil Kowalski, "7 practical animation tips" (pressão em `scale(0.97)`). Força: **prática**.

Motivo: a mesma animação, repetida cem vezes por dia, vira atraso. Fontes: Atlassian (interação 50 a 150 ms, transição 150 a 400 ms, frequente abaixo de 150); Nielsen Norman Group, "Animation Duration" (100 a 500 ms, o frequente fica no começo da faixa); Carbon (70 ms em botão e toggle, 110 ms em fade, 150 ms em pequeno). Força: **prática**.

**1.3 Ação iniciada pelo teclado não é animada.** Atalho, abertura de launcher e repetição de tecla respondem na hora. Quem usa o teclado já espera o resultado e repete a ação centenas de vezes. Mantém-se, no máximo, uma troca curta de cor ou opacidade como feedback. Fontes: Emil Kowalski, "You don't need animations"; Rauno Freiberg, `interfaces`. Força: **prática** (dois praticantes, o exemplo do Raycast).

**1.4 Nunca bloqueie a entrada esperando a animação.** O elemento aceita clique, toque e tecla enquanto anima. A animação começa na hora, sem atraso antes dela. Fontes: Apple HIG, Motion ("não faça a pessoa esperar a animação"); Atlassian (começar imediatamente, não bloquear). Força: **prática**.

**1.5 Um ponto focal por vez.** Anime o elemento em foco, não a tela inteira. Stagger só quando a lista aparece como lista, com o atraso total limitado, e nunca em toda seção rolada. Fontes: Atlassian; Fluent 2 (limitar ao elemento em foco); impeccable, `animate.md`. Força: **prática**.

**1.6 Tempo de resposta não é duração de animação.** Os limites de 0,1 s, 1 s e 10 s (Miller 1968, Card 1991, resumidos pelo Nielsen Norman Group) falam de quanto a pessoa espera por uma resposta do sistema. O limiar de Doherty, 400 ms (1982), é tempo de transação, e a ideia é contestada (Barber e Lucas, 1983). Nenhum dos dois é teto nem meta de animação. Use as faixas do item 2. Força: **forte** para os limites de resposta, **fraca** para o uso deles em animação.

## 2. Quanto dura

**2.1 Faixas.**

- Feedback imediato: **50 a 150 ms**.
- Rotina: **200 a 300 ms**.
- Tela inteira ou grande deslocamento: **400 a 500 ms**.
- Nunca acima de **500 ms** em interface. A partir daí a animação arrasta e vira latência.
- Exceção: gráfico em que a transição carrega dado mudando pode chegar a **cerca de 1 s**.

Motivo: a convergência dos sistemas é 200 a 300 ms na rotina e 500 ms como limite (Primer: "MUST <= 300, NEVER > 500"; Fluent, Polaris, Carbon, M3, Atlassian e Radix ficam na mesma faixa). Em gráfico, a animação existe para a pessoa acompanhar a mudança, e isso pede mais tempo: Heer e Robertson 2007 acharam cerca de 1 s melhor quando a animação carrega o dado, com ganho de rastreio, e o erro cresce com o número de itens animados. Fontes: Nielsen Norman Group, "Animation Duration"; Primer; Heer e Robertson, "Animated Transitions in Statistical Data Graphics" (2007). Força: **prática** (UI) e **forte** (gráfico).

**2.2 A duração cresce com a área e a distância.** Botão e chip são rápidos, folha e card médio ficam no meio, tela cheia é lenta. O mesmo elemento que anda mais longe dura mais. Fontes: Material 3, tokens de duração (50 a 1000 ms, escolhidos por tamanho); Fluent 2. Força: **prática**.

**2.3 A saída é mais curta que a entrada.** A saída dura de **60 a 75% da entrada**: entra em 250 ms, sai em 175 ms. Quem fecha algo quer ver o espaço de volta, e a tela deve liberar a atenção rápido. Fontes: Material 3 (container transform 300 ms de entrada e 250 ms de saída; fade 150 e 75 ms); Atlassian (saída mais rápida); Nielsen Norman Group (entrada 300 ms, saída 200 a 250 ms). Força: **prática**.

Aviso sobre fonte divergente: Josh Comeau usa saída mais longa em casos pontuais (fade-out com atraso). Isso é escolha de autor para um efeito específico, e a regra da skill continua sendo a saída mais curta.

## 3. Curva

**3.1 A entrada desacelera (`ease-out`); a saída curta acelera (`ease-in`).** O elemento que chega pára suave. Na saída curta (até 150 ms), o `ease-in` faz o elemento ganhar velocidade e sumir, e o começo lento quase não se vê. Referência de entrada: `cubic-bezier(0.16, 1, 0.3, 1)`. Fontes: Material 3; Carbon; Primer; Fluent; Atlassian, todos com saída acelerando; Nielsen Norman Group recomenda `ease-in` na saída. Contraponto: Radix usa a mesma curva `(.16, 1, .3, 1)` nas duas pontas, e Comeau usa `ease-in` com saída longa. Força: **prática**.

**3.2 Saída acima de 150 ms arranca logo (`ease-out`).** Toda curva `ease-in` começa parada, e em saída longa a pessoa espera o início do movimento. Medida no PathWise em 04/12/2026 (spec 013), em quanto do caminho o elemento está a 10, 20, 33, 50 e 75% do tempo:

| Curva | 10% | 20% | 33% | 50% | 75% |
|---|---|---|---|---|---|
| Entrada `(0.16, 1, 0.3, 1)` | 49% | 75% | 90% | 97% | 100% |
| `ease-in` `(0.4, 0, 1, 1)` | 2% | 7% | 16% | 32% | 63% |
| Emphasized-accelerate do M3 `(0.3, 0, 0.8, 0.15)` | 1% | 2% | 6% | 15% | 41% |
| `ease-out` `(0, 0, 0.58, 1)` | 16% | 31% | 48% | 68% | 91% |

Um menu que abre em 350 ms com a curva de entrada e fecha em 240 ms com `ease-in` parece fechar mais devagar do que abre, porque aos 80 ms andou 16%. A emphasized-accelerate do M3 começa ainda mais devagar e não serve para isso, ao contrário do que esta skill dizia antes de 04/12. Acima de 150 ms, use `ease-out` `(0, 0, 0.58, 1)` na saída, mantendo a duração de 60 a 75% da entrada (2.3). Fonte: medida no Chrome do Android (Samsung A55) e conta das curvas, spec 013 do PathWise; o limite de 150 ms é heurística. Força: **prática**.

**3.3 Mola sem quique por padrão.** Use mola com bounce 0 (suave) ou amortecimento perto de 1. O quique entra só quando o gesto teve impulso (arrastar e soltar com velocidade, jogar uma folha): a energia do gesto continua no objeto. Em toque simples ou clique, nada de quique. Fontes: Apple WWDC23 ("Animate with springs": bounce 0 é suave, 0,15 ágil, 0,3 elástico, acima de 0,4 com cuidado, e o padrão é 0); Apple WWDC18 ("Designing Fluid Interfaces": quique só com momento); Material 3 Expressive (efeitos com amortecimento 1). Força: **prática**.

**3.4 Cor e opacidade nunca passam do ponto final.** Overshoot em cor ou opacidade vira piscada ou valor inválido. Mola é para posição e escala; cor e opacidade usam curva sem estouro. Na CSS, `linear()` (suporte desde dez/2023) faz mola sem JavaScript, e o valor da curva de cor não pode sair do intervalo 0 a 1. Fontes: Material 3 Expressive (espacial com amortecimento 0,9, efeitos com 1); Comeau (molas para movimento, não para cor). Força: **prática**.

**3.5 Em gesto contínuo, siga o dedo.** Durante o arrasto o objeto acompanha o dedo 1:1, sem curva; a curva e a mola só entram na soltura, partindo da velocidade que o dedo tinha. Fonte: Apple WWDC18. Força: **prática**.

## 4. O que animar (propriedades)

**4.1 Por padrão, `transform` e `opacity`.** Elas não disparam layout nem pintura e rodam na camada de composição. Animar `top`, `left`, `width`, `height` ou `margin` força layout a cada quadro: a web.dev mediu perda de cerca de 50% dos quadros em `top` e `left`, contra cerca de 1% em `transform`. Para tamanho, use `transform: scale()`, FLIP ou grade com `grid-template-rows`. Fontes: web.dev, "Animations guide"; motion.dev, tier list de propriedades. Força: **prática** (medida em navegador, e o ganho depende do aparelho).

**4.2 Blur, `clip-path` e sombra parados são permitidos.** Num elemento isolado que anima só `opacity` ou `transform`, o blur, o `clip-path` e a sombra ficam fixos e vão junto com o elemento. O custo está em recalcular o efeito a cada quadro, e um valor parado não recalcula.

**4.3 Nunca anime o valor do blur, da `box-shadow` ou do `backdrop-filter`.** Animar o raio do blur custou cerca de 90 ms por quadro num Moto G4 (blog do Chrome, 2016). Para ir de um estado a outro, prepare os dois estados prontos (um borrado, um nítido) e cruze as opacidades. Um blur de uns 2 px no cruzamento ajuda a costurar dois estados parecidos (Emil Kowalski). Blur animado, quando indispensável, fica abaixo de 20 px. Fontes: blog do Chrome, "High performance animations"; Emil Kowalski, `performance-cheatsheet` (MIT). Força: **prática**.

**4.4 Cruze dois estados em vez de interpolar.** Para trocar conteúdo, um estado sai (opacidade para 0) enquanto o outro entra (opacidade para 1), sobrepostos. Isso vale para sombra, blur e imagem. Mesma fonte do item 4.3.

**4.5 Nunca `transition: all`.** Ele anima propriedade que ninguém planejou (largura, cor de borda, `filter`) e esconde regressão de desempenho. Liste as propriedades: `transition: opacity 200ms, transform 200ms`. Fontes: Emil Kowalski, `performance-cheatsheet`; Rauno Freiberg, `interfaces`. Contraponto: Bootstrap 4 usa `transition: all .2s ease-in-out`, e shadcn também, o que mostra que a regra não vem pronta nos sistemas. Força: **prática** entre praticantes, **folclore** como norma.

**4.6 `will-change` só na hora.** Aplique um pouco antes de animar e remova ao fim. Cada camada promovida custa memória, e `will-change` fixo em muitos elementos piora o que devia melhorar. Fonte: web.dev; MDN, `will-change`. Força: **prática**.

**4.7 Variável CSS animada recalcula o estilo da subárvore.** Animar `--x` num pai força recalcular todos os filhos que a leem. Anime `transform` direto no elemento. Fonte: motion.dev. Força: **prática**.

**4.8 Pause o que está fora da tela.** Loop, vídeo decorativo, shimmer e partículas param quando saem do viewport ou da aba visível. Fontes: Rauno Freiberg, `interfaces`; Sonner (pausa com a aba oculta). Força: **prática**.

## 5. Início de animação

**5.1 Nunca comece em `scale(0)`.** Nada no mundo físico nasce do nada. Comece em `scale(0.9)` a `0.93` junto com `opacity: 0`. Pressão de botão usa `scale(0.96)` a `0.97`. Fontes: Emil Kowalski, "7 practical animation tips"; Rauno Freiberg. Força: **prática**.

**5.2 `transform-origin` no gatilho.** Popover, menu e tooltip crescem a partir do elemento que os abriu. Modal fica centrado, porque não pertence a um gatilho. Fonte: Emil Kowalski, "7 practical animation tips". Força: **prática**.

**5.3 Tooltip seguinte sem atraso.** Quando um tooltip já está aberto, o próximo abre na hora e sem animação; só o primeiro leva delay (Radix usa 700 ms e janela de pulo de 300 ms) e entrada curta (125 ms, `ease-out`, `opacity: 0` e `scale(0.97)`). Fontes: Radix, tooltip; Emil Kowalski. Força: **prática**.

## 6. Interrupção

**6.1 Transição CSS pode ser interrompida; keyframes não.** A transição reinicia a partir do valor atual (o navegador refaz o destino), então o clique repetido, o hover rápido e o fechar no meio da abertura saem suaves. `@keyframes` salta para o início. Para estado de interface que alterna (abrir e fechar), use `transition`. Fontes: MDN, "Using CSS transitions"; Vercel, Web Interface Guidelines ("animações interrompíveis"). Força: **prática**.

**6.2 `transition-delay` só na regra de entrada.** O atraso se reaplica a cada mudança de estado. Se ele está na regra base, a saída também espera. Coloque o delay no seletor do estado de entrada (`.is-open`) e deixe a regra base sem delay. Fonte: MDN. Força: **norma** (comportamento da especificação).

**6.3 View Transitions não é interrompível.** Para fluxo em que a pessoa pode clicar de novo no meio, não use a API como a única animação. Suporte: Chrome 111, Safari 18 e Firefox 144 no mesmo documento. Fonte: motion.dev, tier list. Força: **fraca** (um autor, observação de comportamento).

## 7. Movimento reduzido e acessibilidade

**7.1 Anime só dentro de `prefers-reduced-motion: no-preference`.** A consulta fica do lado do movimento, não do lado do corte. Quem não tem a preferência declarada (navegador sem suporte, regra esquecida) ganha a UI sem movimento, e o movimento passa a ser opt-in. Fonte: Smashing Magazine, 2021, "Respecting users' motion preferences"; Radix faz assim no código. Força: **prática**.

```css
.painel { opacity: 1; }
@media (prefers-reduced-motion: no-preference) {
  .painel { transition: opacity 200ms, transform 200ms; }
}
```

**7.2 Com movimento reduzido, corte deslocamento, escala, blur, parallax e zoom.** O que fica: troca de cor ou de opacidade de até **150 ms**. A confirmação visual de que a ação aconteceu continua, então reduzir não zera tudo. Fontes: web.dev, "prefers-reduced-motion"; Smashing 2021 (o corte total pode ser pior). Força: **prática**.

**7.3 Sem o atalho `* { animation-duration: 0.01ms !important }`.** Ele joga fora o feedback que a regra 7.2 manda manter, derruba o `animationend` e o `transitionend` que o código escuta (a função fica sem disparar), e a sobrescrita com `!important` briga com qualquer regra do componente. Escreva a exceção em cada componente. Fontes: Smashing 2021; web.dev ("cuidado com código que espera `animationend`"). Força: **prática**. Aviso de fonte: Fluent usa `0.01ms` nos tokens; é o atalho que a regra rejeita.

**7.4 WCAG 2.3.3 (AAA): cor e opacidade não contam como movimento, blur conta.** Por isso o item 7.2 mantém cor e opacidade e corta blur. Fonte: WCAG 2.2, critério 2.3.3 "Animation from Interactions" (e a errata sobre blur). Força: **norma**.

**7.5 WCAG 2.2.2 (A): animação que começa sozinha, dura mais de 5 s e fica ao lado de outro conteúdo precisa de pausa.** O shimmer de skeleton ao lado de conteúdo entra; spinner só fica isento quando é o único conteúdo. Carrossel, fundo animado e ticker oferecem botão de pausa. Fontes: WCAG 2.2, critério 2.2.2 "Pause, Stop, Hide"; Vercel, Web Interface Guidelines (autoplay acima de 5 s com pausa). Força: **norma**.

**7.6 Gatilhos vestibulares.** Os que mais causam enjoo: parallax, scroll-jacking, zoom, objeto grande se movendo, rotação e deslocamento horizontal que a pessoa não esperava. Use com parcimônia e sempre atrás de `no-preference`. Fonte: Val Head, A List Apart, 2015, "Designing Safer Web Animation For Motion Sensitivity". Força: **prática**.

**7.7 Efeito forte tem desligamento, não só redução.** Em jogos e em interfaces com shake, tilt, motion blur ou aberração cromática, a pessoa quer desligar o efeito, não deixá-lo mais fraco. Ofereça controle por efeito, em especial para os que são pesados. Fonte: Xbox Accessibility Guidelines 117 (controle de 0 a 100% por efeito); Game Accessibility Guidelines. Força: **prática**.

**7.8 Movimento nunca é o único portador de informação.** Estado e erro aparecem também em texto, ícone ou cor. Fonte: Apple HIG, Motion. Força: **prática**.

## 8. Padrões por contexto

**8.1 Navegação entre destinos de topo usa fade rápido, não slide.** Trocar de aba ou de seção principal é troca de contexto, não avanço dentro de uma pilha. O slide sugere hierarquia ("fui mais fundo") que não existe ali. Fonte: Fluent 2, motion. Força: **prática**.

**8.2 Sem transição na troca de tema.** Claro e escuro trocam na hora. Uma transição de cor em todos os elementos ao mesmo tempo pisca e custa desempenho. Fonte: Rauno Freiberg, `interfaces`. Força: **prática** (uma fonte).

**8.3 Intensidade por tipo de página.** Dashboard e ferramenta de trabalho têm pouco movimento. Landing e momento de marca podem ter mais, ainda limitado pelo item 2.1. Fonte: ui-craft (MIT), orçamento de intensidade. Força: **fraca**.

### 8.4 Transição de elemento compartilhado

Pesquisa de 03/12 (issue #9). O mesmo elemento muda de lugar entre duas telas, animando de uma posição para a outra. Fonte: Chrome for Developers, View Transitions (https://developer.chrome.com/docs/web-platform/view-transitions); Material Motion (GitHub). Força: **prática**.

- **Duas formas na API View Transitions.** No mesmo documento: `document.startViewTransition()`. Entre documentos: `@view-transition { navigation: auto; }` nas duas páginas, da mesma origem.
- **Suporte informado pelo Chrome.** Mesmo documento: Chrome 111, Safari 18 e Firefox 144 (o número do Firefox não foi confirmado). Entre documentos: Chrome 126 e Safari 18.2.
- **`view-transition-name` único** entre os elementos renderizados; nome repetido faz o navegador pular a transição.
- **Uma transição por vez.** Quando começa outra, a anterior pula para o fim.
- **Trate como melhoria progressiva.** A tela funciona sem ela. No Chrome, navegação acima de 4 s pula a transição.
- **Movimento reduzido:** tire a animação dos pseudo-elementos da transição ou use uma mais discreta (item 7.2).
- **Padrão de referência, container transform do Material:** cartão, item ou botão flutuante que vira a tela de detalhe; entra em 300 ms e volta em 250 ms (item 2.3). Quando o destino não tem relação com o elemento de origem, use fade.
- **Heurística, sem fonte:** não use em navegação frequente, pelo mesmo motivo do item 1.2.
- A transição não é interrompível (item 6.3).

### 8.5 Princípios clássicos de animação em interface

Os reels de @charles.unemployed e @bendoescareer (12/12) listam os princípios da Disney (The Illusion of Life) junto com as leis de UX. Eles vêm da animação de personagem, e nem todos servem a interface. Esta tabela diz quando cada um entra, para não rediscutir a cada reel. Força: **prática**, com a Apple (WWDC18) e os itens acima como autoridade.

| Princípio | Em interface |
|---|---|
| Slow in e slow out | Sempre: é a seção 3. |
| Follow-through (partes assentam depois do corpo) | Só em movimento grande, como painel ou tela que entra; no máximo uma mola sem quique (item 3.3). |
| Arcos | Só em deslocamento longo e livre, como objeto arremessado num gesto. Item de lista e painel andam em linha reta. |
| Antecipação (recuo antes do movimento) | Não entra em toque nem em clique: a resposta começa na hora (item 1.4). Cabe em momento de marca. |
| Exagero | Não entra na pressão, que fica em 0,96 a 0,98 (item 1.2a), nem em dashboard (item 8.3). |
| Ação secundária | Um detalhe que acompanha a ação principal, como o check que se desenha depois do clique. No máximo um por ação. |
| Pico e fim | As pessoas lembram o melhor momento e o final de um fluxo. O cuidado vai para a confirmação do fim, não para a abertura. |

## 9. Como conferir

**No código (grep):**

- `transition: all` e `transition-property: all`: trocar por lista explícita (4.5).
- `animation-duration` ou `transition-duration` com `!important` e `0.01ms` ou `0s` em seletor `*`: remover (7.3).
- Qualquer duração acima de 500 ms em interface; para gráfico, até cerca de 1000 ms (2.1).
- `ease-in`, `ease-in-out` ou emphasized-accelerate em saída com mais de 150 ms: trocar por `ease-out` `(0, 0, 0.58, 1)` (3.2). `ease-out` em saída de até 150 ms: trocar por `ease-in` (3.1).
- `cubic-bezier` com segundo ou quarto valor fora de 0 a 1 em transição de `color`, `background-color` ou `opacity` (3.4).
- `transition` ou `animation` de `filter`, `backdrop-filter`, `box-shadow` ou `blur(` com valor mudando entre estados (4.3).
- `scale(0)` ou `scale(0.0` em estado inicial (5.1).
- `will-change` fixo em CSS de componente, fora de classe aplicada por script (4.6).
- Animação sem estar dentro de `@media (prefers-reduced-motion: no-preference)` ou sem regra equivalente (7.1).
- `transition-delay` fora do seletor do estado de entrada (6.2).
- `@keyframes` usado para alternar abrir e fechar (6.1).
- `transition` em `top`, `left`, `width`, `height` e `margin` (4.1).
- Transição de cor no `html` ou no `body` junto com troca de tema (8.2).
- `animation-iteration-count: infinite` sem pausa fora da tela ou sem controle de pausa (4.8, 7.5).
- `view-transition-name` repetido entre elementos da mesma página; `startViewTransition` ou `@view-transition` sem regra para movimento reduzido (8.4).

**Precisa de captura de tela ou gravação:**

- A duração real de cada gesto frequente, medida na gravação (1.2).
- Interrupção: clicar de novo no meio da abertura e do fechamento, conferindo que o estado não salta (6.1).
- Origem do movimento em popover e em modal (5.2).
- Sobreposição correta no cruzamento de dois estados, sem salto de brilho (4.4).
- A tela com movimento reduzido ligado no sistema: o que sobrou, e se a ação ainda confirma (7.2).
- O gráfico com dado mudando: se dá para acompanhar a mudança em cerca de 1 s (2.1).
- Ação por teclado sem animação, com repetição de tecla pressionada (1.3).

## 10. Fontes que não foram abertas nesta redação

Os números e as afirmações de Material 3 (tokens de duração e de easing), Apple (WWDC18 e WWDC23, HIG), Atlassian, Fluent 2, Carbon, Primer, Radix, MDN, WCAG, Vercel, Emil Kowalski, Rauno Freiberg, Comeau, Val Head, Sonner, ui-craft, Heer e Robertson e Tversky vêm do relatório `pesquisa-movimento-2026-12-03.md`, de 03/12/2026, que os leu nas fontes. Esta redação não reabriu esses documentos. A única fonte lida direto nesta redação foi `animate.md` do plugin impeccable (duração, saída mais rápida que a entrada, `will-change` só durante a animação, movimento reduzido sem apagar o feedback). O `animate.md` aceita entrada focal de 500 a 800 ms; a skill não adota isso, porque a decisão de 03/12 fixa o teto em 500 ms.
