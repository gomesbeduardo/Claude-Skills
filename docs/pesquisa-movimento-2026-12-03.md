# Pesquisa 2 (03/12) — achados por agente

## A4 Conflitos 3-6
C3 toque: WCAG 2.5.8 24 = piso legal (escolhido pela média de sites, cobre todo ponteiro), 2.5.5 44 AAA; Apple 44pt; MS 7,5 mm (~40px, maior p/ frequente/borda/consequência; learn.microsoft.com 2026-11); Parhi 2006 9,2/9,6 mm polegar; NN/g 1cm, 2 mm entre alvos; Hoober 7 mm centro / 12 mm cantos (uxmatters 2017), 49% uma mão, 75% um polegar. Recom: área de toque >=44 no celular (visual pode ser menor), nunca <24 nem encostando; >=48 + folga em ação principal/destrutiva/perto da borda. Teste: bounding box em 390px.
C4 medida: Bringhurst 45-75 (66); Butterick 45-90; Baymard 50-60 ok até 75, ~70ch; WCAG 1.4.8 80 (CJK 40); Dyson&Kipping 1998: 100 cpl mais rápido, 55 preferido; Shaikh&Chaparro 2005: 95 mais rápido. Recom: manter 45-75, 65-75 é alvo de texto longo, não piso; max-width 75ch.
C6 desabilitado: Roselli (atual. 2026-07) não desabilitar; Smashing 2021 aria-disabled + explicar; GOV.UK evitar botão desabilitado; WCAG 1.4.3 isenta inativo (fraco); Material 38% opacidade. Recom: padrão = botão habilitado + validação no envio; se indisponível: aria-disabled, focável, motivo ao lado via aria-describedby, contraste >=3:1.
C5 acento/escuro: Material #121212; Refactoring UI neutros tingidos; Piepenbrock 2014 claro melhor p/ leitura; OLED preto puro ~0,3% economia; 60-30-10 sem origem séria. Recom: manter escuro tingido (#121212–#16181d), "um acento" = heurística de hierarquia; <=1 matiz de acento interativo por vista (status fora); clichê se resolve com matiz/tipo distintos.

## A2 Ciência / perf / a11y
- NN/g resp. times (Miller 1968, Card 1991): 0,1/1/10 s = tempo de RESPOSTA, não duração de animação.
- NN/g animation-duration (~2020): 100-500 ms; toggle ~100; modal 200-300; 400 só p/ grande deslocamento; 500+ arrasta; frequente = mais curta; entrada > saída (300 in / 200-250 out). NN/g: ease-IN na saída (CONFLITA R31).
- Doherty 1982 400 ms = tempo de transação, contestado (Barber&Lucas 1983). Não usar como regra de animação.
- Heer&Robertson 2007: transição animada em gráfico melhora rastreio; ~1 s ideal quando a animação carrega dado; staging ajuda, excesso piora; erro cresce com nº de itens.
- Tversky 2002: animação raramente supera estático equivalente; tem que ser lenta/clara o bastante; controle do usuário ajuda.
- WCAG 2.3.3: cor/opacidade NÃO contam como movimento; errata: blur CONTA. 2.2.2: auto-início >5 s ao lado de outro conteúdo precisa pausar; shimmer de skeleton ao lado de conteúdo é coberto; spinner isento só se for o único conteúdo.
- Val Head ALA 2015: gatilhos vestibulares = parallax, scroll-jacking, zoom, área grande, rotação, deslocamento horizontal inesperado.
- Smashing 2021: query no-preference-first; reduzido ≠ nenhum; corte abrupto pode ser pior; kill-switch perde feedback.
- web.dev: só transform/opacity sem layout/paint e só em camada própria; camadas custam memória; will-change só na hora, remove depois; top/left perdeu ~50% frames vs 1%.
- Chrome blog 2016: animar raio de blur ~90 ms/frame Moto G4; solução: pré-borrar e cruzar opacidade; promover o pai.
- motion.dev tier list: transform, opacity, filter, clip-path no compositor (blur caro); bg-color/color/border-radius só paint; width/height/margin layout; View Transitions tier C (não interrompível); var CSS força recalc.
- MDN: transição CSS interrompida recomeça do valor atual (retarget); delay reaplica → delay só na regra de entrada; transitioncancel.
- linear(): baseline dez/2023, permite mola sem JS; overshoot só em pressionar/soltar, não saída.
- INP bom ≤200 ms; animação no compositor não bloqueia (inferência).
- View Transitions: Chrome 111, Firefox 144, Safari 18 (same-doc).
Recom C1: animar transform/opacity; blur/clip-path/sombra estáticos ok em elemento isolado animando só opacity/transform; nunca animar raio de blur, box-shadow, backdrop-filter → cruzar 2 estados. Blur conta como movimento p/ reduced motion.
Recom C2: sem movimento em ação de alta frequência/repetição de teclado; manter mudança curta de cor/opacidade como feedback.

## A3 Praticantes / repos / jogos
- Emil 7 tips: tooltip seguinte sem delay/anim; tooltip 125 ms ease-out, opacity0+scale .97; popover origem no gatilho, modal centrado; escala inicial .9-.93; <300 ms; curvas ease-out custom; ~2px blur para costurar crossfade.
- Emil performance-cheatsheet (emilkowalski/skills, MIT): blur animado <20px; sem transition:all.
- Emil "You don't need animations": nunca animar ação iniciada por teclado; sem anim em hover muito usado; launcher aberto centenas de vezes sem anim (Raycast). Rauno idem.
- Rauno interaction-design: ação leve dispara no meio do gesto, destrutiva só no fim; gesto contínuo aplica escala direto.
- raunofreiberg/interfaces (56 regras, sem licença): <200 ms; diálogo de ~0.8; botão .9-.96; pausar loop fora da tela; tema sem transição; @media(hover:hover); input >=16px; nunca mudar peso no hover; menu aninhado com cone de previsão; dropdown abre no mousedown; UI otimista com rollback; feedback perto do gatilho; tooltip sem conteúdo interativo; botão desabilitado sem tooltip.
- Vercel web-interface-guidelines: animação interrompível; autoplay >5 s com pausa; destrutivo pede confirmação ou desfazer; avisar saída com alteração não salva; sem autofocus no toque; touch-action manipulation; overscroll-behavior contain em modal.
- Apple WWDC18 Designing Fluid Interfaces: sem timer escondido; destacar no toque-baixo, confirmar no soltar (arrastar p/ fora cancela); seguir dedo 1:1; quique só com momento; damping 100% tap / 80% swipe; destino pela posição projetada (velocidade); rubber-band nas bordas; molas por damping+response; histerese ~10pt; tap único atrasa 0,5 s se há duplo toque.
- Comeau: molas p/ movimento, não cor/opacidade; hover em pai parado; delay de saída (fade-out 400 c/ delay 300; entrada 100); Comeau usa ease-in e saída MAIS LONGA (contrário R31); reduced = transition none.
- Sonner: toast 4000 ms, 3 visíveis, swipe 45px ou 0,11 px/ms, pausa ao interagir/aba oculta, loading não some; anim 400 ms; reduced remove transições.
- Vaul: ease [0.32,0.72,0,1], 0.5s, fecha a 25% da altura ou vel 0.4; bloqueia arraste 500 ms após abrir; drag start 2px mouse/10px toque.
- cmdk: 1º item selecionado a cada consulta; sem debounce; ignora IME; Home/End; scroll nearest.
- Radix tooltip: abre 700 ms, janela de pulo 300 ms; Tab abre sem delay; Esc fecha.
- ui-craft (MIT): orçamento de intensidade por tipo de página; sem bounce/elastic; sem stagger em tudo.
- Jogos: GAG lista shake, tilt, motion blur, aberração cromática; risco soma; Xbox XAG 117 slider 0-100% por efeito; jogadores pedem desligar, não reduzir.
- Som: sem fonte primária; só "opcional".

## A1 Design systems antigo x atual (movimento)
- M1 (2014-16): desktop 150-200, mobile ~300, grande ~375; entra 225/sai 195; >400 lento; curvas standard (.4,0,.2,1), decel entrada, accel saída. m1.material.io/motion/duration-easing.html
- M3 tokens 50..1000 ms (short1..extra-long4); duração cresce com área/distância; standard (.2,0,0,1), emphasized-decel (.05,.7,.1,1), emphasized-accel (.3,0,.8,.15); container transform 300 in/250 out; fade 150 in / 75 out. material-web tokens + Android Motion.md
- M3 Expressive molas: espacial damping .9 (fast 1400/default 700/slow 300); efeitos damping 1 (sem overshoot) → cor/opacidade não quicam. Velocidade por tamanho: botão rápido, sheet default, tela cheia lento.
- Apple WWDC23: molas = duração + bounce; 0 suave, .15 ágil, .3 elástico, >.4 cuidado; default bounce 0; velocidade contínua na interrupção.
- Apple HIG Motion (json): não fazer esperar animação; evitar movimento em interação frequente; dispensar na direção coerente com a entrada; movimento não pode ser único portador de informação. Sem ms.
- Carbon: produtivo x expressivo; 70 botão/toggle, 110 fade, 150 pequeno, 240 toast, 400 expansão grande, 700 dim; curvas de saída próprias (ease-in-like); expressivo só em momento significativo.
- Atlassian (motion uplift): interação 50-150, transição 150-400 (dropdown 150, modal 250); frequente <150; ease-out entra, ease-in sai, saída mais rápida; começar imediatamente; um ponto focal por vez; não bloquear; teste: se tirar não perde informação, não anima; reduced = instantâneo e UI funciona sem movimento.
- Fluent 2: duração escala com tamanho; "no motion"; limitar ao elemento em foco; navegação entre destinos principais = fade rápido, não slide. tokens 50-500.
- SLDS v1: 50/100/200/400.
- jQuery 200/400/600 swing; Bootstrap 3 fade .15 linear, collapse .35; Bootstrap 4 transition all .2s ease-in-out (contradiz R33) + anima height.
Tendência: global único (2006-13) → por dispositivo (M1) → tokens por tamanho/importância → molas (2021+).
Recom C2: por frequência: frequente só feedback 50-150 ms; raro/significativo 200-400, foco 500+; teste Atlassian; nunca bloquear.

## A5 Tokens reais nos repos (HEAD dez/2026)
- Rotina 200-300 ms converge (Primer: "MUST <=300, NEVER >500"; Fluent, Polaris, Carbon 150/240, M3, Atlassian 200/250, BS5 .2s, USWDS .15s, Radix 140-200). Micro 50-150.
- Entrada decel; SAÍDA accel em Primer(easeIn), Carbon, M3, Fluent, Atlassian. Radix usa (.16,1,.3,1) nas duas.
- Reduced motion no código = none/~0 (M3, M2, Carbon, Fluent .01ms, Polaris, USWDS c/ $essential, BS5); Radix anima só em no-preference.
- Foco 2-3px em :focus-visible, offset 0-2 (Carbon inset -2); nunca outline:none sem substituto.
- Espaço base 4 (Polaris, Radix, Fluent, Atlassian, Carbon); GOV.UK 5.
- Desabilitado: tokens de cor (Carbon, Fluent, Primer, Polaris, USWDS) x opacidade (.5 shadcn/GOV.UK, .38 M3, .4 Atlassian, .65 Bootstrap). aria-disabled só USWDS; Fluent disabledFocusable.
- Escuro: M3 #141218, Primer #0D1117, Polaris #1A1A1A, Atlassian #1F1F21, Fluent #292929, Carbon #161616(inf), shadcn ~#0A0A0A. Ninguém #121212 exato.
- Toque: M3/M2 48, Primer coarse 44 / fine 16; Carbon xs 24 "mínimo"; shadcn botão 36, Polaris 28.
- Medida: só USWDS (44-88ex, base 64ex).
- Só transform/opacity: nenhum DS segue (Fluent anima cor/borda; shadcn e BS5 transition all).
- Bootstrap 3→5→6: foco outline 5px auto → box-shadow .25rem 25% → outline 3px offset 1; disabled .65 sempre; reduced motion ausente no 3.
- Atlassian tem easing-spring em linear() de 64 pontos (overshoot 1.024).
