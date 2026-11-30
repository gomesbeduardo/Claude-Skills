# Pesquisa de design para a skill fundamentos-de-design (30/11/2026)

Material bruto para a próxima versão da skill. Nada daqui entrou na skill ainda; cada item espera aprovação do responsável. Força: norma, pesquisa, prática convergente, opinião de um autor, folclore. "De memória" quer dizer que o pesquisador não abriu a fonte nesta rodada.

## 1. Regras novas (fora de raio e cor)

### Espaçamento
1. Proximidade: espaço dentro do grupo menor que entre grupos; rótulo mais perto do próprio campo que do campo de cima. Prática convergente (Gestalt; NN/g para rótulos). https://www.nngroup.com/articles/web-form-design/
2. Espaçamento só da escala fechada (8 a 10 valores), sem px avulso. Prática convergente; grade de 4/8 pt da Apple não verificada.
3. Padding óptico: lado do ícone com 2 a 4 px a menos que o lado do texto; corrigir o deslocamento do ícone dentro do SVG. Opinião (Jakub). https://jakub.kr/writing/details-that-make-interfaces-feel-better
4. `text-box: trim-both cap alphabetic` para o padding parecer igual em botão e selo. Chrome/Edge 133, Safari 18.2; Firefox incerto; usar `@supports`. https://developer.chrome.com/blog/css-text-box-trim
5. Linhas de lista e menu sem zona morta entre itens clicáveis: aumente o padding, não o gap. Opinião (Rauno). https://interfaces.rauno.me

### Tipografia
6. Altura de linha sem unidade, cerca de 1,5 no corpo e 1,1 a 1,3 em títulos. Prática convergente. https://www.joshwcomeau.com/css/custom-css-reset/
7. Letter-spacing negativo em texto grande, positivo em caixa alta pequena. Sem fonte primária nesta rodada; não citar números.
8. Medida de 45 a 75 caracteres (Butterick aceita até 90; Chrome sugere 60ch). https://practicaltypography.com/line-length.html
9. `text-wrap: balance` em títulos, `pretty` em parágrafos; nunca em `*`, e evitar balance em caixa com fundo ou borda. Prática convergente. https://developer.chrome.com/docs/modern-web-guidance/guides/visual-design/typography.md.txt
10. `font-variant-numeric: tabular-nums` em colunas, contadores, preços que mudam. Prática convergente (Jakub, Rauno, Vercel).
11. Não mudar o peso da fonte no hover ou no selecionado (desloca o layout). Opinião (Rauno).
12. Tamanhos em rem; `clamp()` com máximo até 2,5× o mínimo para o zoom de 200% funcionar. Ligado a WCAG 1.4.4.
13. Campo com 16 px ou mais no celular (o iOS dá zoom abaixo disso); `font: inherit` nos controles. Prática convergente.
14. Caracteres certos: reticências, aspas curvas, espaço não separável entre número e unidade. Opinião (Vercel). https://github.com/vercel-labs/web-interface-guidelines

### Alinhamento óptico
15. Triângulo de play: o centro visual fica perto da base reta; empurre o triângulo para a ponta. Opinião, sem pesquisa.
16. Ícones com o mesmo traço e alinhados à altura x ou à linha das maiúsculas do texto ao lado. De memória.

### Sombra e elevação
17. Uma fonte de luz: todas as sombras na mesma direção. Prática convergente. https://www.joshwcomeau.com/css/designing-shadows/
18. Sombras em camadas (2 a 5, deslocamento e desfoque dobrando, alfa baixo) em vez de uma grande; não animar sombra em camadas. Prática convergente.
19. Quanto mais alta a elevação, maior deslocamento e desfoque e menor opacidade. Comeau.
20. Sombra tingida com o matiz do fundo, não preto com alfa. Opinião (Comeau).
21. Anel de 1 px na sombra em vez de borda quando a superfície fica sobre fundos variados. Opinião, com discordância (Carta e Fluent preferem borda).
22. Contorno interno de 1 px em imagens (`outline: 1px solid rgba(0,0,0,.1); outline-offset: -1px`). Opinião (Jakub).
23. Escuro: elevação por superfície mais clara (Material 2: 5% a 1dp até 16% a 24dp; o Material 3 usa tons). Norma de fornecedor.

### Estados e interação
24. Alvo de toque mínimo 24×24 px (WCAG 2.5.8, AA); 44×44 em ação principal ou toque (2.5.5, AAA). Norma. https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
25. Hover só com `@media (hover: hover)`. Prática convergente.
26. Foco nunca some; usar `:focus-visible`; cabeçalho fixo não pode cobrir o foco (`scroll-padding-top`). Norma (WCAG 2.4.7 e 2.4.11).
27. Desabilitado: `disabled` tira o controle da navegação e ninguém descobre o motivo; prefira `aria-disabled` com explicação. Discordância entre autores. https://adrianroselli.com/2024/02/dont-disable-form-controls.html
28. Tempo de resposta: até 0,1 s sem indicador; acima de 1 s, indicador; acima de 10 s, porcentagem e cancelar. Esqueleto na faixa de 1 a 10 s. Pesquisa (Nielsen). https://www.nngroup.com/articles/response-times-3-important-limits/
29. Depois de enviar, travar o botão até a resposta; antes, deixar ativo para a pessoa ver os erros. Prática convergente.

### Movimento
30. Transição de interface até 200 a 300 ms (Emil: até 300; Rauno: até 200). https://emilkowal.ski/ui/7-practical-animation-tips
31. Ease-out para entrar e sair; ease-in parece lento; saída mais curta que a entrada. Prática convergente.
32. Pressão com `scale(0.97)`; nunca animar a partir de `scale(0)`, começar em 0,9 ou mais; `transform-origin` no gatilho. Opinião convergente.
33. Animar só `transform` e `opacity`; nunca `transition: all`; não animar ação frequente e banal. Prática convergente.
34. `prefers-reduced-motion`: tirar movimento decorativo, manter o funcional curto; cuidado com código que espera `animationend`. Norma. https://web.dev/articles/prefers-reduced-motion
35. Sem transição na troca de tema; pausar animação fora da tela. Opinião (Rauno).

### Layout
36. `scrollbar-gutter: stable` no contêiner que rola. Norma (MDN, Baseline 2024).
37. Reservar espaço para imagem, vídeo e carregamento (`aspect-ratio`, largura e altura); CLS bom até 0,1. Norma. https://web.dev/articles/cls
38. Imagem com `display: block; max-width: 100%`. Prática convergente.
39. Texto longo: truncar ou quebrar, `min-width: 0` em filho de flex; testar texto curto, médio e muito longo; estado vazio convida a criar o primeiro item. Prática convergente.
40. Áreas seguras com `env(safe-area-inset-*)`; `overscroll-behavior: contain` em modal. Prática convergente.

### Formulários
41. Rótulo acima do campo; uma coluna; largura do campo proporcional ao conteúdo esperado. Pesquisa (NN/g).
42. Placeholder não substitui rótulo. Pesquisa (NN/g). https://www.nngroup.com/articles/form-design-placeholders/
43. Erro ao lado do campo, com mais que cor, mantendo o que a pessoa digitou; foco no primeiro erro ao enviar. Prática convergente.
44. `type`, `inputmode`, `autocomplete` e `name` corretos; nunca bloquear colar; sem corretor em e-mail e código. Norma HTML e prática.

### Dez primeiras, por impacto
Alvo de toque (24); rótulo, placeholder e erro (41 a 43); campo de 16 px no celular (13); espaço reservado contra deslocamento (36, 37); foco visível e desabilitado descobrível (26, 27); hover e movimento reduzido (25, 34); movimento básico (30 a 33); sombras (17 a 22); detalhes de tipografia (6, 8 a 10); proximidade, escala e padding óptico (1 a 3, 15).

Lacunas: nenhuma discussão útil de fórum apareceu (HN, Reddit, X, Bluesky); HIG da Apple, Material 3 e Refactoring UI não foram lidos na fonte; números do Jakub vieram resumidos e precisam ser conferidos na página.

## 2. Skills prontas para adaptar

| ordem | repositório | licença | o que aproveitar |
|---|---|---|---|
| 1 | github.com/emilkowalski/skills | MIT | tabela de duração e easing, "sem ease-in", saída mais curta, pressão em 0,97, checklist de revisão de animação. Vira `movimento.md`. |
| 2 | github.com/plugin87/ux-ui-agent-skills | MIT (conferir subpastas) | ideia de checar contraste por estado (hover, foco, desabilitado) e validar tokens. Grande demais para copiar inteiro. |
| 3 | github.com/ehmo/platform-design-skills | MIT | referência de alvo de toque e navegação por plataforma (Web e Android). |
| 4 | github.com/yonatangross/orchestkit, `design-system-tokens` | MIT | referência curta de DTCG e Style Dictionary; versões citadas são inconsistentes, conferir na documentação. |
| 5 | github.com/tech-leads-club/agent-skills, `accessibility` | MIT no repo, CC-BY-4.0 nos SKILL.md | checklist por POUR; atualizar de WCAG 2.1 para 2.2. |
| 6 | github.com/addyosmani/web-quality-skills, `accessibility` | MIT | checklist de auditoria WCAG 2.2; ler antes. |
| 7 | github.com/anthropics/knowledge-work-plugins, `design/` | Apache-2.0 | ideias de design-handoff e accessibility-review (base 2.1). |
| 8 | github.com/ghaida/intent | CC0 | acessibilidade com linguagem de designer; o caminho de licença mais seguro. |
| 9 | github.com/nextlevelbuilder/ui-ux-pro-max-skill | MIT | só ideias de checklist; as paletas por tipo de produto brigam com a regra das duas bases e um acento. |
| 10 | github.com/Leonxlnx/taste-skill | MIT | pular; regras vagas. |

Também vistos e descartados: raintree-technology/apple-hig-skills (texto da HIG é da Apple), shadcn-ui/ui `skills` (não lido), community-access/accessibility-agents e erichowens/some_claude_skills (não lidos), zanwei/human-interface-guidelines-skill (pequeno), alexsnchz/skills (sem licença: só leitura). Contagens de estrelas acima de 100 mil vieram da API e parecem infladas.

Licença: preferir CC0, MIT e Apache; reescrever em português com as próprias palavras, mantendo números e fontes; registrar cada origem em `skills/SOURCES.md` (URL, commit, licença, autor, data). MIT exige manter o aviso de copyright no trecho copiado; Apache exige NOTICE e registro de mudanças; CC-BY-4.0 exige atribuição e aviso de alteração. Nunca copiar repositório sem licença nem texto da HIG.
