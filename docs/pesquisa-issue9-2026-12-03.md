# Pesquisa da issue #9 (03/12): três termos sem regra e Unslop

Pesquisador com fonte primária; as páginas citadas foram abertas, salvo onde está dito.

## Tela esqueleto

- Abaixo de 1 s, nem esqueleto nem spinner; spinner de 2 a 10 s; barra de progresso acima de 10 s. Esqueleto para carga de página inteira; spinner para um módulo só; upload e conversão com barra. (NN/g, https://www.nngroup.com/articles/skeleton-screens/)
- O esqueleto espelha o layout final (bloco grande é imagem, barra fina é texto, a mais grossa é título); só cabeçalho e rodapé não vale. (NN/g)
- Esqueleto só na primeira carga de contêiner (cartão, lista, tabela); nunca em botão, campo, toast, menu ou modal; poucos segundos, depois indicador de progresso; o leitor de tela precisa saber que carrega. (Carbon, https://carbondesignsystem.com/patterns/loading-pattern/)
- Reservar tamanho e forma para não deslocar o layout; tirar assim que o conteúdo chega; brilho só quando a espera é perceptível. (Atlassian, https://atlassian.design/components/skeleton/usage)
- CLS bom até 0,1, ruim acima de 0,25 no p75. (web.dev, https://web.dev/articles/cls)
- Brilho automático por mais de 5 s ao lado de outro conteúdo precisa de pausa (WCAG 2.2.2, nível A). Inferência: brilho que vira bloco parado com movimento reduzido evita o problema.
- `aria-busy="true"` na região viva enquanto carrega, de volta a `false` no fim; testar em leitor de tela real. (MDN)
- Estudos de espera percebida são fracos e se contradizem (Viget 2017 e uma tese de 2024, não abertos).

## Revelação progressiva

- Mostrar primeiro as poucas opções mais importantes; o resto num segundo nível, decidido com dados de uso. Mais de 2 níveis costuma ter usabilidade ruim. O gatilho é visível e o rótulo diz o que abre. Não serve quando as etapas dependem umas das outras. (NN/g, https://www.nngroup.com/articles/progressive-disclosure/)
- Semântica: o controle é botão com `aria-expanded` verdadeiro/falso; Enter e Espaço alternam. (WAI-ARIA APG, https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/)
- "Não esconder campo obrigatório nem erro" não tem fonte nas páginas abertas; fica como heurística.

## Transição de elemento compartilhado

- View Transitions: mesmo documento com `document.startViewTransition()`; entre documentos com `@view-transition { navigation: auto; }` nas duas páginas, mesma origem. Suporte informado pelo Chrome: mesmo documento no Chrome 111, Safari 18, Firefox 144; entre documentos no Chrome 126 e Safari 18.2 (o número do Firefox não foi confirmado). (https://developer.chrome.com/docs/web-platform/view-transitions)
- `view-transition-name` único entre os elementos renderizados; nome repetido pula a transição. Só uma transição por vez; a nova faz a anterior pular para o fim. Tratar como melhoria. Navegação acima de 4 s no Chrome pula a transição.
- Movimento reduzido: tirar a animação dos pseudo-elementos ou usar uma mais discreta.
- Material container transform: cartão, item ou botão flutuante que vira a tela de detalhe; entra em 300 ms e volta em 250 ms; destino sem relação usa fade. (Material Motion.md no GitHub)
- "Não usar em navegação frequente" é inferência, sem fonte.

## Unslop

A Unslop do reel do volkan.js não foi encontrada. O candidato mais próximo, https://github.com/theclaymethod/unslop (MIT), traz perfil de voz, modo que só aponta, varredura de frase, estrutura e silhueta, e conferência de que números, nomes e negações sobrevivem à reescrita. Recomendação: manter a `stop-slop`; se quiser ganho, acrescentar a conferência de preservação e o padrão de resumo repetido e fecho moralista, depois de ler as referências da `stop-slop` para não duplicar.

## Falhas

m3.material.io e m2.material.io sem conteúdo; Viget e Medium bloquearam; Polaris redireciona sem conteúdo; tabela do caniuse não veio.
