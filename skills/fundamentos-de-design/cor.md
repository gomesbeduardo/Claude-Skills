# Cor: duas bases, um acento, papéis e contraste

Legenda da força: **norma** (WCAG ou especificação), **forte** (pesquisa replicada), **prática** (design systems convergem), **fraca** (estudo isolado ou efeito pequeno), **folclore** (regra de ofício sem fonte).

## 1. A regra

Uma paleta de interface tem duas bases e um acento.

- **As duas bases dão o clima.** Uma escura e uma clara, quase sempre com uma leve tinta do mesmo matiz (cinzas frios, cinzas quentes). São fundo, superfície, texto e borda: a maior parte da tela.
- **O acento é o que a pessoa lembra.** Uma cor de croma alta, usada pouco: CTA principal, foco, estado ativo ou selecionado, um dado-chave. Um matiz de acento interativo por vista; as cores de status (erro, sucesso, aviso) ficam fora dessa conta. A identidade vem do matiz escolhido e da tipografia, não de um número maior de cores.

Exemplos do reel de @pierredelcourr, com o contraste calculado (WCAG 2.x):

| clima | base 1 | base 2 | acento | acento × base 1 | acento × base 2 |
|---|---|---|---|---|---|
| frio | Obsidian Black `#111217` | Ice Grey `#DFE5EB` | Racing Red `#EF233C` | 4,4 | 3,3 |
| tech | Deep Charcoal `#18181C` | Electric Violet `≈#753BFA` | Acid Lime `≈#B9F500` | 13,6 | 4,3 |
| doce | Raspberry Pink `≈#BC1651` | Pale Pink `≈#FFD0DF` | Butter Yellow `#FFE164` | 4,8 | 1,1 |

Valores com ≈ foram medidos nos pixels do vídeo. O que a tabela mostra:

- O vermelho sobre o preto dá 4,4: serve para botão e ícone (3:1), não para texto pequeno (4,5:1). Texto branco sobre esse vermelho dá 4,2 e também falha em texto pequeno.
- O amarelo sobre o rosa claro dá 1,1, ou seja, some. O acento só funciona sobre a base escura. Uma paleta bonita no moodboard pode falhar na tela.
- A lima sobre o branco dá 1,3. A lima é preenchimento com texto escuro, nunca texto sobre fundo claro.

## 2. Por quê

- **Isolamento (efeito von Restorff, 1933).** Um item diferente numa série homogênea é mais notado e mais lembrado. Força: **forte** para o efeito; **fraca** para prever que um tom específico "vai ser lembrado" numa interface.
- **Saliência pré-atentiva** (Treisman e Gelade 1980; Healey e Enns 2012). A cor salta antes da leitura, mas só quando o alvo é único em relação ao fundo. Cada acento a mais tira força dos outros, porque a saliência é relativa. Força: **forte** em laboratório; o "um acento por vista" é a aplicação disso à UI (inferência).
- **Clima vem de luminosidade e saturação, mais que do matiz** (Valdez e Mehrabian 1994). Saturação e brilho explicam melhor a sensação de calma ou de ativação. Por isso bases escuras e pouco saturadas leem como sóbrias, e um acento de croma alta lê como energia. Força: **fraca a moderada** (amostra de estudantes, estímulo de laboratório).
- **Significado depende do contexto** (Elliot e Maier 2014). Vermelho em prova sinaliza perigo; em convite, atração. Os efeitos existem, são pequenos e vários não replicaram. Infográfico de "psicologia das cores" (azul gera confiança) é **folclore**: não use como justificativa.
- **Cor de marca e personalidade** (Labrecque e Milne 2012): vermelho associado a excitação, azul a competência, e a adequação da cor à marca importa. Força: **fraca a moderada**, culturalmente limitada.
- **Filosofia.** Use a cor para indicar ação e estado, e dê a cada cor um significado fixo. Se você espalha o acento pela tela, ele deixa de apontar para algo. O Carbon da IBM segue a mesma linha: cinzas na maior parte da interface, azul para ação, outras cores com parcimônia.

## 3. O 60-30-10

Regra de decoração de interiores: 60% da área numa cor dominante, 30% numa secundária, 10% no destaque. Não há autor, publicação nem estudo conhecido. Força: **folclore**, útil como intuição de proporção.

Na UI: 60 é fundo e superfície, 30 é texto, bordas, navegação e painéis, 10 é o acento. Leia como "acento em até uns 10% da área", nunca como contrato. Ela quebra em:

- dashboards e gráficos, que precisam de várias cores categóricas;
- interface escura, onde os neutros passam de 90% da área;
- telas de marca em cor chapada.

## 4. Papéis e tokens

Três camadas (prática de Radix, Carbon, shadcn e Material):

1. **Primitivos:** a escala crua (`violet-50` a `violet-950`, `gray-…`).
2. **Semânticos:** o papel (`bg`, `surface`, `text`, `text-muted`, `border`, `accent`, `on-accent`, `focus`, `danger`, `success`, `warning`). Cada superfície tem o par de texto que vai sobre ela.
3. **Componente:** só quando um componente precisa fugir do semântico (`button-primary-bg`).

Componente lê a camada 2. Trocar a marca ou o tema mexe só no mapeamento 1 → 2.

Referências de papel:

- **Radix Colors**, escala de 12 passos: 1–2 fundo, 3–5 fundo de elemento (normal, hover, ativo), 6–8 bordas e anel de foco, 9–10 sólido (o acento mora no 9), 11–12 texto. Força: **prática**.
- **shadcn/ui:** cada cor tem o par `-foreground`. `primary` é a ação de maior ênfase. Cuidado com o nome: `accent` no shadcn é o fundo de hover, foco e item ativo de menu, não o acento de marca. O acento de marca do shadcn é o `primary`.
- **Material 3:** papéis primary, secondary, tertiary, os `*-container`, surface, os `on-*` (cor do conteúdo sobre a superfície), outline e error, com paletas tonais em HCT. O contraste vem da diferença de tom. Não foi conferido na fonte nesta pesquisa (a página não carregou).

Marca e status separados: se a marca é vermelha (o `#EF233C` do reel), o `danger` precisa de outro tom e sempre de ícone ou texto, senão o botão principal parece um erro.

## 5. Contraste

Norma vigente: WCAG 2.2.

- Texto normal: 4,5:1 (SC 1.4.3). Texto grande (24px, ou 18,66px em negrito): 3:1.
- Borda de controle, ícone que carrega sentido, estado (foco, selecionado), anel de foco: 3:1 contra o que está em volta (SC 1.4.11).
- A cor nunca é o único sinal (SC 1.4.1): ícone, texto ou forma junto. Cerca de 8% dos homens têm alguma deficiência para vermelho e verde. Cores que precisam ser distinguidas diferem em luminosidade, não só no matiz; azul e laranja funcionam melhor que vermelho e verde.
- APCA e o WCAG 3: o WCAG 3 ainda é rascunho (Working Draft de setembro de 2026) e diz que o algoritmo de contraste ainda será definido. Use o WCAG 2.2 para conformidade; o APCA serve só como segunda opinião.
- Calcule, não estime. Script:

```python
def lum(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def contraste(a, b):
    a, b = lum(a), lum(b)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)

print(round(contraste('#EF233C', '#111217'), 2))  # 4.43
```

Liste os pares reais do sistema (texto sobre cada superfície, `on-accent` sobre `accent`, borda sobre fundo, foco sobre fundo) e calcule cada um em cada tema.

## 6. Escalas em OKLCH

Monte as escalas em OKLCH (ou OKLab), não em HSL. No OKLab, o mesmo L dá o mesmo brilho percebido em matizes diferentes; no HSV, o erro de luminosidade medido por Ottosson foi de 11,59, contra 0,20 no OKLab. Na prática: passos com L fixo por posição da escala, croma reduzida perto do branco e do preto, matiz constante. Trocar o matiz do acento mantém o contraste. O Tailwind v4 usa OKLCH na paleta padrão (não conferido nesta pesquisa). Força: **forte** (medido pelo autor).

## 7. Modo escuro

- **Fundo escuro tingido, entre `#0D1117` e `#1A1A1A`, sem preto puro** (decisão de 03/12). Referências: Material `#121212`, Primer (GitHub) `#0D1117`, Polaris (Shopify) `#1A1A1A`. Preto puro com texto branco cria halo no texto e borrão ao rolar em telas OLED. A economia de bateria do preto puro no OLED é de cerca de 0,3% (valor da pesquisa de 03/12, fonte primária não reaberta), pequena demais para pesar contra o conforto de leitura. A tinta é leve, do mesmo matiz das bases (frio, quente). Força: **prática**.
- Elevação por luminosidade: superfície mais alta, mais clara (Material, Carbon).
- Acento menos saturado e mais claro no escuro, para não vibrar e manter o contraste. O Material usa tom 80 no escuro e 40 no claro (não conferido).
- **Na revisão, "um acento e fundo escuro tingido" não é marcado como cara de IA.** A crítica da skill `frontend-design` a esse par não vale aqui: a regra desta skill é deliberada (decisão de 03/12), e o design system e o brief do projeto mandam sobre ambas.
- **Ressalva (12/12): violeta ou roxo saturado com brilho é marcado.** O sinal de IA mais citado nos reels é o acento violeta com brilho (glow) ou o gradiente roxo-azul: a skill Unslop o procura primeiro (reel de @volkan.js), e os comentários dos reels de @diego.a.does e @murphmaxxing repetem o mesmo. Num projeto sem marca que exija violeta, escolha outro matiz; se o violeta ficar, ele vai sem brilho e sem gradiente. Brilho só em indicador de estado pequeno. Força: **opinião** recorrente, sem fonte primária.
- Não inverta a paleta mecanicamente. Remapeie os papéis da camada semântica e recalcule os pares.

## 8. Onde o acento entra e onde não entra

Entra:
- CTA principal (um por vista);
- anel de foco e estado ativo ou selecionado;
- um dado-chave num gráfico ou num número de destaque;
- link, quando o sistema não tiver cor própria de link.

Não entra:
- texto corrido;
- superfície grande (fundo de seção, card inteiro), a não ser que a tela seja de marca em cor chapada e isso seja uma escolha;
- dois CTAs competindo na mesma vista;
- status de erro, sucesso ou aviso.

## 9. No Claude Design

- `tokens.json`: um token por papel, com `usage` dizendo onde entra e com qual par. Exemplo:
  `{"name": "accent", "value": {"light": "#EF233C", "dark": "#FF4D5E"}, "usage": "CTA principal e foco. Um por vista. Texto sobre ele: on-accent. Nunca em texto pequeno sobre bg."}`
- O tema principal vem primeiro: token sem valor num tema herda o do primeiro.
- `README.md` do sistema: a seção de cor diz quais são as duas bases, qual é o acento, onde ele entra e não entra, e a tabela de pares com o contraste calculado. Um par da marca que falha fica registrado com a nota, sem esconder.
- Design pronto: confira a seção 8 e os pares da seção 5 antes de entregar.

## 10. Fontes

- Von Restorff (1933) e revisões: https://en.wikipedia.org/wiki/Von_Restorff_effect
- Treisman e Gelade (1980), teoria da integração de atributos, Cognitive Psychology 12 (citado de memória)
- Healey e Enns (2012), atenção e memória visual em visualização, IEEE TVCG (citado de memória)
- Valdez e Mehrabian (1994), efeitos da cor nas emoções, J. Exp. Psychology: General 123(4) (citado de memória)
- Elliot e Maier (2014), psicologia da cor, Annual Review of Psychology 65 (citado de memória)
- Labrecque e Milne (2012), cor de marca e personalidade, J. Acad. Mark. Sci. 40 (citado de memória)
- Ottosson (2020), OKLab: https://bottosson.github.io/posts/oklab/
- Radix Colors, a escala de 12 passos: https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale
- shadcn/ui, tema: https://ui.shadcn.com/docs/theming
- IBM Carbon, cor: https://carbondesignsystem.com/elements/color/overview/
- Material 3, papéis de cor: https://m3.material.io/styles/color/roles
- Material, tema escuro: https://m2.material.io/design/color/dark-theme.html
- Apple HIG, cor: https://developer.apple.com/design/human-interface-guidelines/color
- WCAG 2.2, SC 1.4.3: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
- WCAG 2.2, SC 1.4.11: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
- WCAG 2.2, SC 1.4.1: https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html
- WCAG 3.0, rascunho: https://www.w3.org/TR/wcag-3.0/
- 60-30-10 em decoração: https://www.livingetc.com/us/advice/is-the-60-30-10-rule-outdated
- Reel de @pierredelcourr: https://www.instagram.com/reel/Dfa860wIQn4/

Não verificado: origem do 60-30-10, estudo que meça o excesso de acento, papéis e HCT do Material 3, HIG da Apple, Tailwind v4, os papers citados de memória.
