# Vocabulário de design

Trinta e dois termos para spec, brief e revisão usarem as mesmas palavras. Origem: reel de @charles.unemployed (20 termos, mais 5 na legenda), resumido em `docs/proposta-skills-no-fluxo.md`; os 7 últimos vieram dos reels de @charles.unemployed, @bendoescareer e @ariakitjs vistos em 12/12. Cada linha traz a definição e, quando existe, o arquivo desta skill com a regra. "Sem regra própria" quer dizer que o termo é só vocabulário por enquanto.

## Tipografia

| Termo | Definição | Regra |
|---|---|---|
| Kerning | Ajuste do espaço entre um par específico de letras (por exemplo A e V). | Sem regra própria |
| Tracking | Espaçamento uniforme aplicado a um trecho inteiro de texto (`letter-spacing`). | Sem regra própria |
| x-height | Altura das letras minúsculas sem haste, medida no "x"; define o tamanho aparente da fonte. | Sem regra própria |
| Entrelinha | Distância vertical entre linhas de texto (`line-height`). | `tipografia-e-espaco.md`, seção 3 |
| Medida | Largura da linha de texto, em caracteres; 45 a 75, alvo de 65 a 75 em texto longo. | `tipografia-e-espaco.md`, seção 2 |
| Viúva | Última linha de um parágrafo sozinha no topo da coluna ou da página seguinte. | Sem regra própria |
| Órfã | Primeira linha de um parágrafo sozinha no fim da coluna ou da página. | Sem regra própria |
| Números tabulares | Algarismos de largura igual (`tabular-nums`), para colunas e contadores não pularem. | `tipografia-e-espaco.md`, seção 3; `interacao.md`, seção 9 |

## Espaço, layout e toque

| Termo | Definição | Regra |
|---|---|---|
| Centro óptico | Ponto onde o elemento parece centrado, que difere do centro geométrico (ícone de play, triângulo, texto com ícone). | `tipografia-e-espaco.md`, seção 4 (padding óptico) |
| Deslocamento de layout | Conteúdo que muda de posição depois de carregar (layout shift, CLS). | `tipografia-e-espaco.md`, seção 5 (reservar espaço) |
| Área segura | Região da tela livre de recortes, barra de gestos e cantos arredondados (`safe-area-inset`). | `tipografia-e-espaco.md`, seção 5 |
| Alvo de toque | Área clicável ou tocável de um controle, de 44 px ou mais no celular. | `tipografia-e-espaco.md`, seção 1 |

## Cor

| Termo | Definição | Regra |
|---|---|---|
| OKLCH | Espaço de cor com luminosidade, croma e matiz, em que o mesmo L dá o mesmo brilho percebido. | `cor.md`, seção 6 |
| Neutro tingido | Cinza com uma leve tinta do matiz da marca, em vez de cinza puro. | `cor.md`, seções 1 e 7 |

## Movimento

| Termo | Definição | Regra |
|---|---|---|
| Ease-out | Curva que começa rápida e desacelera no fim; a de entrada, de resposta ao gesto e de saída com mais de 150 ms. | `movimento.md`, seção 3 |
| Escalonamento (stagger) | Entrada de itens de uma lista com pequeno atraso entre eles. | `movimento.md`, item 1.5 |
| Animação que nasce da origem | O elemento cresce a partir do gatilho que o abriu (`transform-origin`). | `movimento.md`, item 5.2 |
| Animação interrompível | Animação que pode ser revertida ou redirecionada no meio sem pulo, em geral transição CSS. | `movimento.md`, seção 6 |
| Transição de elemento compartilhado | O mesmo elemento muda de lugar entre duas telas, animando de uma posição para a outra. | `movimento.md`, item 8.4 |
| Antecipação | Pequeno recuo antes do movimento principal, para a pessoa ver que ele vem. | `movimento.md`, item 8.5 |
| Follow-through | Partes que continuam se mexendo um instante depois que o corpo para, e então assentam. | `movimento.md`, item 8.5 |
| Arcos | Movimento por uma curva em vez de uma linha reta. | `movimento.md`, item 8.5 |
| Pico e fim | As pessoas lembram de um fluxo pelo melhor momento e pelo final. | `movimento.md`, item 8.5 |

## Interação e fluxo

| Termo | Definição | Regra |
|---|---|---|
| Affordance | Pista visual de que o elemento pode ser usado e de como (botão que parece apertável). | Sem regra própria |
| Combobox | Campo de texto com lista de opções filtrável. | `interacao.md`, seção 3 (busca) |
| Estado vazio | O que a área mostra quando ainda não há conteúdo, com a ação que cria o primeiro item. | `interacao.md`, seção 1 |
| Atualização otimista | A interface mostra o resultado na hora e desfaz se a requisição falhar. | `interacao.md`, seção 7 |
| Revelação progressiva | Mostrar só o necessário agora e abrir o resto sob demanda (detalhes, passos). | `interacao.md`, seção 11 |
| Tela esqueleto | Contorno cinza do conteúdo que carrega, no lugar de um spinner. | `interacao.md`, seção 10 |
| Lei de Hick | Mais opções, decisão mais lenta. | Sem regra própria |
| Lei de Miller | A memória de curto prazo guarda cerca de 7 itens; agrupe a informação. | Sem regra própria |
| Triângulo seguro | Área entre o ponteiro e o submenu em que o menu não fecha. | `interacao.md`, seção 5 |

## Origem dos termos

Seis dos termos (atualização otimista, animação que nasce da origem, animação interrompível, revelação progressiva, tela esqueleto, transição de elemento compartilhado) eram assuntos que a skill ainda não cobria em 03/12. Os seis ganharam regra nos arquivos de movimento e de interação; os três últimos vieram da pesquisa da issue #9 do repositório Claude-Skills.
