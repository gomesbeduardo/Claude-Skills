# Interação: estados, formulários, busca, gestos e escrita de interface

Legenda da força: **norma** (WCAG ou especificação), **prática** (design systems e bibliotecas convergem), **código** (comportamento lido no código de uma biblioteca), **opinião** (um autor, sem replicação), **sem fonte primária** (dito em vídeo ou por costume, não verificado).

Durações e curvas de easing não ficam aqui. Quando uma regra abaixo diz "sem animação" ou cita um tempo de interação (700 ms de tooltip, 4 s de toast), o tempo é de comportamento. Duração e curva de animação estão em `movimento.md`.

## 1. Estados de todo controle

Todo controle interativo (botão, link, campo, item de menu, aba, cartão clicável) define seis estados antes de ser considerado pronto: hover, foco, desabilitado, carregando, erro e vazio.

| Estado | Regra | Por quê |
|---|---|---|
| Hover | Muda cor, fundo ou borda. Nunca muda peso da fonte nem o tamanho do vizinho. Só dentro de `@media (hover: hover)` (seção 5) | Trocar o peso mexe na largura do texto e desloca o que está ao lado (Rauno) |
| Foco | Anel de 2 a 3 px em `:focus-visible`, com `outline-offset` de 0 a 2 px e contraste de 3:1 contra o entorno. Nunca `outline: none` sem substituto | WCAG 2.4.7 e 2.4.11 (**norma**); Carbon, Primer, Fluent e Bootstrap convergem em 2 a 3 px (**prática**). `:focus-visible` mostra o anel no teclado e esconde no clique |
| Desabilitado | Seção 2 | |
| Carregando | O controle fica no lugar, mantém a largura, mostra indicador e impede um segundo envio (seção 7) | Largura que muda desloca o layout; segundo envio duplica a ação |
| Erro | Mensagem junto do campo, com ícone ou texto além da cor, mantendo o que a pessoa digitou; no envio, o foco vai ao primeiro campo com erro | WCAG 1.4.1 (**norma**); NN/g e design systems (**prática**) |
| Vazio | Diz o que a área mostrará e oferece a ação que cria o primeiro item | **Prática** |

Cabeçalho fixo não pode cobrir o elemento focado: use `scroll-padding-top` com a altura dele (WCAG 2.4.11).

Placeholder também precisa de 4,5:1 e nunca substitui o rótulo (WCAG 1.4.3; NN/g).

## 2. Controle desabilitado (decisão de 03/12)

Os autores discordam: Adrian Roselli e GOV.UK pedem para não desabilitar; USWDS usa `aria-disabled`; o Fluent oferece `disabledFocusable`; shadcn e Material usam o atributo nativo com opacidade. A decisão do responsável:

1. **Padrão: botão habilitado e validação no envio.** O erro aparece no envio, junto do campo, dizendo o que falta. O botão desabilitado não explica nada, e quem usa teclado ou leitor de tela nem chega a ele.
2. **Se precisar bloquear** (ação indisponível por permissão ou estado):
   - `aria-disabled="true"` em vez de `disabled`, para o controle continuar focável e anunciado;
   - o motivo em texto visível, ligado por `aria-describedby`;
   - contraste de 3:1 ou mais no controle (WCAG 1.4.11 cobre o componente que ainda é operável por foco; trate o estilo como o mínimo, não como licença para sumir);
   - a aparência vem de um **token de cor** (`bg-disabled`, `text-disabled`), nunca de `opacity`, porque opacidade derruba o contraste do texto e da borda ao mesmo tempo e muda com o fundo;
   - o clique não faz nada e não envia (o `aria-disabled` não bloqueia sozinho: a função precisa checar).
3. **Sem tooltip em botão desabilitado.** O motivo fica visível no texto da seção 2.2, não escondido num hover que o toque e o teclado não alcançam.

Tokens de cor para desabilitado: Carbon, Fluent, Primer, Polaris e USWDS. Opacidade: shadcn e GOV.UK (0,5), Material (0,38), Atlassian (0,4), Bootstrap (0,65). Força: **prática** dividida, e a escolha por token é a do responsável.

## 3. Barra de busca

Checklist do reel de @teseria.dev (Feel check ep. 14), a barra gerada por IA contra a desenhada:

1. **Um campo só.** Sem gradiente e sem botão "Buscar". Enter busca.
2. **Lupa de ícone**, da biblioteca de ícones do projeto, nunca emoji.
3. **Placeholder com exemplo real**, que pode alternar entre exemplos ("Buscar 'faturas'"). Ele não substitui o rótulo acessível (`aria-label` ou rótulo oculto).
4. **Dica do atalho** no campo (⌘K no Mac, Ctrl K no resto), e o atalho abre mesmo.
5. **Foco levanta a barra** (elevação ou anel) e muda o ícone ou a cor dele.
6. **Botão de limpar aparece quando há texto**, com alvo de toque adequado, devolve o foco ao campo e some quando o campo está vazio.
7. **Som em foco, busca e limpar:** opcional. **Sem fonte primária**: é opinião do autor do reel, e o som precisa de interruptor e respeitar o silêncio do aparelho. Não vira exigência.

Quando a busca é uma lista filtrável ou uma paleta de comandos, o comportamento do `cmdk` (**código**) é o ponto de partida:

- o primeiro item fica selecionado a cada consulta nova, para Enter já agir;
- filtrar não leva debounce (o filtro local é barato e o atraso vira sensação de lentidão);
- ignorar teclas durante composição IME (`event.isComposing`), senão Enter confirma o caractere e dispara a ação;
- Home e End vão ao primeiro e ao último item;
- o item selecionado rola para a vista com `scrollIntoView({ block: "nearest" })`, que não move a lista quando ele já está visível;
- pelo teclado, a ação não anima (decisão 2 de 03/12, detalhe em `movimento.md`).

## 4. Gestos

Fonte: Apple, WWDC18, "Designing Fluid Interfaces"; Rauno Freiberg, "Interaction design" e `interfaces`. Força: **prática** de plataforma, com a Apple como autoridade para toque.

- **Destaque no toque-baixo, confirmação no soltar.** O botão acende quando o dedo encosta e age quando o dedo sai. Arrastar para fora do alvo cancela.
- **Siga o dedo 1:1.** Durante o arraste o objeto acompanha o dedo sem atraso nem suavização. A suavização entra só depois de soltar.
- **Ação leve no meio do gesto, destrutiva só no fim.** Marcar como lido pode disparar na metade do deslize; apagar só no fim, com possibilidade de desfazer (seção 7).
- **O destino vem da posição projetada.** Ao soltar, calcule onde o objeto chegaria com a velocidade atual e decida a partir daí (abrir ou fechar, qual página). Um arraste curto e rápido conta como intenção.
- **Elástico nas bordas.** Passando do limite, o objeto resiste e volta, em vez de parar seco.
- **Quique só com impulso.** O quique cabe quando o gesto soltou com velocidade. Toque simples ou troca de cor não quicam (decisão 10 de 03/12).
- **Histerese de cerca de 10 pt.** O gesto só começa a mover o objeto depois de o dedo andar uns 10 pt, para o tremor do toque não virar arraste. (Vaul usa 2 px com mouse e 10 px com toque.)
- **Evite toque duplo na ação principal.** Esperar um segundo toque obriga o toque único a esperar cerca de 0,5 s. A Apple recomenda não depender de timer escondido.
- **Slider: a alça pequena tem área de toque de 44 px, e tocar na trilha leva a alça até o ponto tocado.** Daí em diante a alça segue o dedo 1:1, como em todo arraste. Fonte: reel de @cielowebdesign (12/12); a área de 44 px vem da seção 8. Força: **prática**.

## 5. Tooltip, menu e hover

**Tooltip** (Radix Tooltip, **código**; Emil Kowalski; Rauno):

- abre depois de 700 ms de hover;
- janela de pulo de 300 ms: passando de um gatilho a outro dentro dela, o seguinte abre **sem atraso e sem animação**;
- abre na hora com Tab (foco por teclado) e fecha com Esc;
- sem conteúdo interativo (link, botão) dentro: quem precisa de interação quer um popover;
- sem tooltip em botão desabilitado (seção 2).

**Menu** (Rauno, **prática**):

- submenu usa **cone de previsão**: enquanto o ponteiro cruza em direção ao submenu, o item de baixo não rouba o hover. Sem isso, o submenu fecha no caminho;
- o cone é um **triângulo seguro** entre o ponteiro e as bordas do submenu, recalculado a cada movimento. Um atraso fixo para fechar resolve o mesmo problema, mas deixa todo submenu lento, inclusive quando a pessoa quer de fato trocar de item;
- quando o submenu tem conteúdo fora do retângulo dele (um cartão com botão abaixo, por exemplo), a área segura vira um polígono que cobre esse conteúdo também, para o ponteiro chegar em diagonal sem fechar o menu. Fonte: Ariakit, reel de @ariakitjs (12/12). Força: **prática** (biblioteca);
- o menu suspenso abre no `mousedown`, não no `click`, como os menus nativos.

**Hover** (Rauno, Vercel):

- só dentro de `@media (hover: hover) and (pointer: fine)`. No toque o hover "gruda" depois do toque. Nada essencial depende de hover;
- ao animar a aparição de um filho ao passar o mouse, aplique o hover no **pai parado** e anime o **filho**. Se o pai se move, o ponteiro sai dele e o hover pisca (Josh Comeau).

## 6. Toast, drawer e desfazer

**Toast** (Sonner, **código**):

- some sozinho em cerca de 4 s;
- pausa o relógio com hover, com interação e com a aba oculta;
- o toast de **carregando nunca some sozinho**: ele vira sucesso ou erro;
- no máximo cerca de 3 visíveis; os outros esperam na fila;
- toast confirma, não é o único canal de um erro que a pessoa precisa corrigir (esse fica junto do campo).

**Drawer** (Vaul, **código**):

- o arraste fica bloqueado nos primeiros 500 ms depois de abrir, para o toque que abriu não fechar;
- fecha quando passa de 25% da altura ou quando a velocidade do arraste passa do limite (acima de 0,4, limiar do Vaul);
- `overscroll-behavior: contain` no conteúdo rolável, para não rolar a página por trás.

**Destrutivo** pede confirmação **ou** desfazer (Vercel Web Interface Guidelines, **prática**). Prefira o desfazer num toast quando a ação é reversível; use a confirmação quando não dá para reverter, com o botão dizendo a ação ("Excluir projeto"), não "OK".

**Alteração não salva:** avise antes de sair da tela, fechar o modal ou recarregar.

## 7. Envio e UI otimista

- **UI otimista:** a interface mostra o resultado na hora e desfaz se a requisição falhar (rollback), avisando o que voltou. Só serve quando a falha é rara e reversível. Força: **prática** (Rauno).
- **Feedback perto do gatilho:** o resultado aparece junto do botão ou do campo que a pessoa acionou ("Copiado" no próprio botão), não só num toast no canto.
- **Botão de envio:** fica habilitado até a requisição **começar**. Daí em diante entra o estado de carregando e o segundo clique não envia (evita duplicar). Ao terminar ou falhar, volta ao normal. Isso não contradiz a seção 2: o bloqueio dura enquanto a requisição existe e o motivo está na tela.

## 8. Toque e celular

- **Sem autofocus no toque.** O teclado cobre metade da tela e a pessoa perde o contexto (Vercel). Autofocus só onde o campo é a razão da tela, e em desktop.
- **Campo com fonte de 16 px ou mais.** O Safari do iOS dá zoom na página ao focar campo menor (Rauno; **prática**, comportamento do navegador).
- **`touch-action: manipulation`** nos controles: tira o atraso do toque duplo para zoom e mantém rolagem e pinça.
- **`overscroll-behavior: contain`** em modal, drawer e lista com rolagem própria.
- `type`, `inputmode`, `autocomplete` e `name` corretos; nunca bloquear colar.
- Alvo de toque de 44 px ou mais (decisão 3 de 03/12).
## 9. Escrita de interface

- **O botão diz a ação, com verbo:** "Salvar alterações", "Criar projeto", "Enviar convite". Evite "OK", "Enviar" solto ou "Sim" quando a pergunta é longa.
- **O erro diz o problema e a saída:** "A senha precisa de 8 caracteres ou mais", não "Senha inválida". Sem culpar a pessoa, sem código interno.
- **Tempo relativo vira data absoluta depois de cerca de uma semana:** "há 3 horas", "ontem", e depois "12 de nov." (com o ano quando não é o atual). O valor absoluto fica no `title` ou no `<time datetime>`.
- **Números que mudam usam numerais tabulares** (`font-variant-numeric: tabular-nums`): contadores, preços em coluna, relógio e porcentagem. Dígitos de largura variável fazem o número tremer a cada troca.
- Rótulo acima do campo, uma coluna, largura do campo proporcional ao conteúdo (NN/g).

## 10. Carregamento e tela esqueleto

Pesquisa de 03/12 (issue #9). Força: **prática**, salvo onde dito.

**Qual indicador usar, pelo tempo de espera** (NN/g):

| Espera | Indicador |
|---|---|
| Abaixo de 1 s | Nenhum, nem esqueleto nem spinner |
| De 2 a 10 s | Spinner |
| Acima de 10 s | Barra de progresso, com opção de cancelar |

Esqueleto serve à carga de página inteira; spinner serve a um módulo só; upload e conversão levam barra de progresso.

**Abertura em paralelo.** Antes de escolher indicador, veja se a espera precisa existir. As requisições de abertura que não dependem umas das outras saem juntas, e a tela mostra cada parte assim que ela chega, em vez de esperar a última. Quando a espera ainda é visível, cada linha mostra o próprio estado (feito, carregando, esperando), e um contador diz quanto falta ("18 de 20"). Medir vem antes de corrigir. Caso do reel de @arjay_the_dev (12/12): a abertura de um app caiu de 2,0 s para 0,2 s só com isso. Força: **prática**.

**Regras da tela esqueleto:**

- **Só na primeira carga de um contêiner** (cartão, lista, tabela). Nunca em botão, campo, toast, menu ou modal. Dura poucos segundos; se passar, troque por indicador de progresso (Carbon).
- **Espelha o layout final.** Bloco grande onde vai a imagem, barra fina para texto, a mais grossa para o título. Esqueleto só de cabeçalho e rodapé não vale (NN/g).
- **Reserva o tamanho e a forma do conteúdo**, para o layout não se deslocar quando ele chega. O CLS (deslocamento cumulativo de layout) é bom até 0,1 e ruim acima de 0,25, no percentil 75 (web.dev). Tire o esqueleto assim que o conteúdo chega (Atlassian).
- **Brilho (shimmer) só quando a espera é perceptível** (Atlassian). Com movimento reduzido, vira bloco parado; essa parte é **inferência**, não vem de fonte. Brilho automático por mais de 5 s ao lado de outro conteúdo exige pausa (WCAG 2.2.2, nível A, **norma**; ver `movimento.md`, item 7.5).
- **O leitor de tela precisa saber que carrega:** `aria-busy="true"` na região viva enquanto carrega e de volta a `false` no fim (MDN). Teste num leitor de tela real.

Os estudos de espera percebida são fracos e se contradizem (Viget, 2017, e uma tese de 2024, ambos sem abrir). Não use "o esqueleto parece mais rápido" como argumento; use os limites de tempo e a reserva de espaço.

## 11. Revelação progressiva

Pesquisa de 03/12 (issue #9). Força: **prática** (NN/g) e **norma** (APG) nos itens indicados.

- **Mostre primeiro as poucas opções mais importantes** e deixe o resto num segundo nível. O que fica em cada nível se decide com dados de uso (NN/g).
- **No máximo 2 níveis.** Acima disso a usabilidade costuma ser ruim (NN/g).
- **Gatilho visível, com rótulo que diz o que abre** ("Opções avançadas de envio", não "Mais") (NN/g).
- **Não serve quando as etapas dependem umas das outras**: a pessoa precisa ver o encadeamento (NN/g).
- **Semântica de botão de divulgação:** o controle é um `<button>` com `aria-expanded` verdadeiro ou falso; Enter e Espaço alternam (WAI-ARIA APG, padrão Disclosure, **norma**).
- **Heurística, sem fonte nas páginas abertas:** nunca esconda campo obrigatório nem erro dentro de um trecho recolhido.

## 12. Como conferir

**Por busca no código (`grep`):**

- `outline: none` ou `outline: 0` sem `:focus-visible`, `box-shadow` ou `outline` substituto na mesma regra.
- `:hover` fora de `@media (hover: hover)`.
- `opacity` em seletor `:disabled`, `[disabled]` ou `[aria-disabled]` em vez de token de cor.
- `disabled` em botão de envio de formulário sem estado de carregando; `autoFocus`/`autofocus` em componente de toque.
- `font-size` abaixo de 16 px em `input`, `select`, `textarea`; falta de `touch-action: manipulation`; modal ou drawer sem `overscroll-behavior`.
- `font-variant-numeric: tabular-nums` ausente onde há contador, preço ou relógio.
- Debounce no filtro de lista local; falta de `isComposing` em campo com Enter; `scrollIntoView` sem `block: "nearest"`.
- Botão com texto "OK", "Sim" ou "Enviar" solto; `aria-describedby` junto de `aria-disabled`.
- Esqueleto dentro de `button`, `input`, toast, menu ou modal (seção 10); região que carrega sem `aria-busy`.
- Gatilho de recolher com `div` ou `span` clicável em vez de `button`, ou sem `aria-expanded` (seção 11).

**Por screenshot ou uso real:**

- Seis estados de um controle lado a lado (hover, foco por Tab, desabilitado, carregando, erro, vazio).
- Barra de busca: lupa, dica do atalho, elevação no foco, botão de limpar só com texto.
- Tooltip: espera, troca entre gatilhos sem atraso, Tab e Esc.
- Gestos no aparelho: destaque no toque, cancelar arrastando para fora, resistência na borda, destino pela velocidade.
- Toast pausando no hover; drawer sem fechar logo após abrir; desfazer do destrutivo.
- Erro com texto além da cor, foco no primeiro erro, texto digitado mantido.
- Carregamento: o esqueleto tem a mesma forma do conteúdo final e o layout não pula na troca (CLS até 0,1); com movimento reduzido o brilho para; leitor de tela anuncia o carregamento.
- Revelação progressiva: o rótulo do gatilho diz o que abre, Enter e Espaço alternam, e nenhum campo obrigatório nem erro fica escondido.

## Fontes

- Apple, WWDC18, Designing Fluid Interfaces: https://developer.apple.com/videos/play/wwdc2018/803/
- Rauno Freiberg, Interfaces (56 regras): https://github.com/raunofreiberg/interfaces
- Emil Kowalski, 7 dicas práticas de animação: https://emilkowal.ski/ui/7-practical-animation-tips
- Rauno Freiberg, Interaction design: https://rauno.me/craft/interaction-design
- Emil Kowalski, tooltips e animações: https://emilkowal.ski/ui/you-dont-need-animations
- Radix Tooltip: https://www.radix-ui.com/primitives/docs/components/tooltip
- Sonner: https://github.com/emilkowalski/sonner
- Vaul: https://github.com/emilkowalski/vaul
- cmdk: https://github.com/pacocoursey/cmdk
- Vercel Web Interface Guidelines: https://github.com/vercel-labs/web-interface-guidelines
- Josh Comeau, hover e transições: https://www.joshwcomeau.com/animation/css-transitions/
- Adrian Roselli, "Don't Disable Form Controls": https://adrianroselli.com/2024/02/dont-disable-form-controls.html
- GOV.UK Design System, botão: https://design-system.service.gov.uk/components/button/
- USWDS, botão: https://designsystem.digital.gov/components/button/
- Fluent UI, Button (`disabledFocusable`): https://react.fluentui.dev/?path=/docs/components-button-button--docs
- WCAG 2.2, SC 2.4.7 e 2.4.11: https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html
- WCAG 2.2, SC 1.4.11: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
- NN/g, placeholder em formulário: https://www.nngroup.com/articles/form-design-placeholders/
- Reel de @teseria.dev, "Feel check ep. 14: search bar": https://www.instagram.com/p/DgcoM4PRYz5/
- NN/g, telas esqueleto: https://www.nngroup.com/articles/skeleton-screens/
- Carbon, padrão de carregamento: https://carbondesignsystem.com/patterns/loading-pattern/
- Atlassian, uso do esqueleto: https://atlassian.design/components/skeleton/usage
- web.dev, CLS: https://web.dev/articles/cls
- MDN, `aria-busy`
- NN/g, revelação progressiva: https://www.nngroup.com/articles/progressive-disclosure/
- WAI-ARIA APG, padrão Disclosure: https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/

Os valores de Sonner, Vaul, cmdk e Radix vêm da pesquisa de 03/12 (`docs/pesquisa-movimento-2026-12-03.md`, seções A3 e A5), lida pelo código dos repositórios. O WWDC18 e o Rauno também foram lidos naquela pesquisa. O som na busca não tem fonte primária.
