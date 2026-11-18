# Partido, setorização e conforto — o julgamento de projeto

Esta é a parte que não está em norma. Duas plantas podem cumprir todos os mínimos legais e uma delas ser boa e a outra ruim. A diferença está aqui.

## 1. Setorização

Toda residência se organiza em três zonas. A qualidade do partido está em **como elas se tocam**, não em quais ambientes existem.

| Zona | Ambientes | Caráter |
|---|---|---|
| **Social** | Sala de estar, jantar, varanda, lavabo, home office de atendimento | Recebe visita, é o que se mostra |
| **Íntima** | Dormitórios, suítes, banheiros sociais, closet, sala de TV íntima | Privacidade, silêncio, controle de ruído |
| **Serviço** | Cozinha, área de serviço, despensa, dormitório de serviço, garagem | Trabalho doméstico, sujeira, ruído, cheiro |

**Regras que se sustentam na prática:**

1. **Não se atravessa a zona íntima para chegar na social, nem vice-versa.** Um dormitório que se acessa passando pela sala de jantar é erro de partido, não de layout.
2. **A circulação vertical e o hall são as articulações.** Um bom partido tem um ponto de distribuição de onde saem as três zonas. Quando não existe esse ponto, a sala vira corredor.
3. **A sala não é corredor.** Se o fluxo entrada → dormitórios ou entrada → cozinha atravessa a área de estar, o sofá nunca vai ter uma parede tranquila e a sala perde o uso.
4. **A cozinha é a rótula entre social e serviço.** Ela precisa de conexão fácil com a sala de jantar (servir) e com a área de serviço (trabalhar). Cozinha sem acesso direto à área de serviço obriga a atravessar a casa com roupa suja.
5. **Banheiro social não se vê da sala.** Porta de banheiro voltada para a mesa de jantar ou para o sofá é um dos erros mais comuns e mais fáceis de resolver — gira-se a porta, cria-se uma antecâmara, ou muda-se o lado da abertura.
6. **Acesso de serviço separado do social**, quando o terreno permite. Entregas, lixo e gás não deveriam passar pela porta social.
7. **Ruído.** Área de serviço, garagem e sala de TV não colam na cabeceira de dormitório. Parede de dormitório contra parede de dormitório do vizinho é melhor que contra sala.

## 2. Fluxograma

Antes das paredes, desenhe o grafo: cada ambiente é um nó, cada conexão é uma aresta, e a espessura da aresta é a frequência do fluxo diário. As arestas grossas (quarto→banheiro, cozinha→jantar, entrada→hall) precisam ser curtas e diretas. As finas podem ser longas.

Se o fluxograma tem uma aresta grossa longa, o partido está errado — e nenhum ajuste de layout conserta.

Ao produzir o diagrama para o usuário, use `visualize:show_widget` com o módulo `diagram`: blocos agrupados por zona (uma cor por zona), arestas com espessura proporcional ao fluxo, setas de acesso social e de serviço, indicação de norte e da direção dos ventos dominantes.

## 3. Orientação solar — hemisfério sul

No Brasil, o sol descreve a trajetória a **norte** no inverno. Isso inverte a intuição de quem aprendeu em bibliografia europeia.

| Face | Insolação | Uso recomendado |
|---|---|---|
| **Norte** | Sol o ano todo, mais intenso e mais baixo no inverno; fácil de sombrear com beiral horizontal | Melhor face. Estar, jantar, dormitórios em clima frio, varanda |
| **Leste** | Sol da manhã, luz suave, temperatura amena | Dormitórios, cozinha, área de café |
| **Oeste** | Sol da tarde, baixo, quente e difícil de sombrear (o beiral não pega sol baixo) | Serviço, garagem, depósito, circulação. **Evitar dormitório sem brise ou proteção vertical** |
| **Sul** | Pouca ou nenhuma insolação direta; luz difusa constante, mais frio e úmido | Serviço, banheiros, despensa, ateliê (luz constante). Em clima frio como o Sul do país, evitar ambiente de permanência prolongada |

**Sombreamento:** face norte se protege com **beiral ou brise horizontal** (o sol vem alto). Faces leste e oeste exigem **proteção vertical ou móvel** — persiana, brise vertical, vegetação — porque o sol vem baixo e um beiral não alcança.

O Brasil tem 8 zonas bioclimáticas (NBR 15220-3), e as diretrizes mudam entre elas. Santa Maria e a maior parte do RS estão em zonas frias, onde a estratégia é o oposto do Nordeste: **captar sol, reduzir infiltração de ar, usar inércia térmica**. Não aplique receita de clima quente a projeto no Sul.

## 4. Ventilação natural

**Ventilação cruzada** exige aberturas em **paredes opostas ou perpendiculares**, e um caminho livre entre elas. Uma casa com todas as janelas na mesma fachada não ventila, por mais janela que tenha.

Ao analisar, trace as rotas de ar: entrada → percurso interno → saída. Se a rota morre numa parede cega ou numa porta que fica fechada, não há ventilação cruzada, apenas renovação local.

- A abertura de **entrada** menor que a de saída aumenta a velocidade do ar interno.
- **Efeito chaminé:** abertura alta (lanternim, janela alta, vão de escada) tira o ar quente por diferença de densidade. Funciona sem vento, e é o que salva ambientes internos.
- Portas internas e bandeiras (aberturas acima da porta) fazem parte do sistema — planta com ventilação cruzada que depende de todas as portas abertas ventila mal na prática.
- Banheiro e cozinha precisam de exaustão própria: o ar sujo não deve atravessar os demais ambientes para sair.

## 5. Catálogo de erros recorrentes

Este é o material de leitura rápida ao analisar. A maioria dos problemas reais de planta está aqui, e nenhum deles aparece na conta de área.

### Portas e aberturas
- Duas portas que colidem ao abrir, ou porta que bate no móvel.
- Porta abrindo sobre o interruptor — o interruptor fica atrás da folha aberta.
- Porta de banheiro visível da sala de estar ou da mesa de jantar.
- Vaso sanitário de frente para a porta, visível quando ela abre.
- Porta abrindo para dentro de banheiro pequeno, consumindo a área de manobra.
- Porta de dormitório com 0,70 m — a cama e o guarda-roupa não passam.
- Janela na única parede onde caberia o guarda-roupa ou a cabeceira da cama.
- Sentido de abertura de porta não representado, ou representado sem arco.

### Circulação e fluxo
- Sala usada como corredor de passagem para os dormitórios.
- Corredor longo e cego, sem iluminação natural em nenhuma extremidade.
- Circulação com menos de 0,80 m.
- Cozinha sem ligação direta com a área de serviço.
- Entrada social dando direto na sala de jantar, sem transição.
- Área de serviço acessível apenas pela cozinha, obrigando a atravessá-la com roupa suja.

### Mobiliabilidade
- Cama de casal com menos de 0,50 m livres em um dos lados.
- Geladeira sem os 0,85 m frontais, ou com a porta abrindo contra parede adjacente.
- Fogão colado na parede lateral, sem bancada de apoio.
- Fogão embaixo de janela (corrente de ar apaga a chama e a cortina pega fogo).
- Mesa de jantar sem 0,75 m para puxar a cadeira em algum dos lados.
- TV posicionada na parede curta de sala estreita, com distância insuficiente.

### Construtivo
- Prumadas hidráulicas espalhadas: banheiro, cozinha e área de serviço em cantos opostos.
- Prumada de esgoto de 100 mm em parede de 0,12 m.
- Pilar caindo em vão de porta, ou pilar de 0,20 m em parede de 0,15 m.
- Laje sem apoio de viga — só aparece quando se desenha o corte.
- Escada sem pé-direito livre de 2,00 m no ponto de passagem inferior.
- Escada com degraus fora de Blondel, ou com degrau de altura diferente dos demais.
- Cobertura com água sem destino, ou inclinação incompatível com a telha especificada.
- Área molhada no mesmo nível da área seca.

### Representação
- Falta norte, escala ou cotas de nível.
- Soma das cotas parciais não fecha com a cota total.
- Área declarada no ambiente não confere com as dimensões cotadas.
- Esquadrias sem designação e sem quadro de esquadrias.
- Hierarquia de linha ausente: corte, vista e projeção com o mesmo peso.
- Projeção de cobertura desenhada como tracejada em vez de traço-e-dois-pontos.
- Cotas duplicadas ou cotagem horizontal em corte.

## 6. Como escrever a crítica

O objetivo é que a pessoa **enxergue o problema sozinha da próxima vez**. Isso significa que cada apontamento tem quatro partes:

1. **O fato**, com a evidência lida no desenho.
2. **A consequência prática** — o que acontece na vida real de quem mora ali, ou na obra.
3. **A referência**, quando existir, e o esclarecimento de se é norma, recomendação ou boa prática.
4. **O ajuste mínimo** que resolve, separado da solução ideal quando as duas forem diferentes.

E reconheça o que está bom, com a mesma especificidade que usa para criticar. "A cozinha está bem resolvida porque o triângulo de trabalho fecha em 4,20 m com bancada de apoio dos dois lados do fogão" ensina tanto quanto um erro apontado. Elogio genérico não ensina nada.
