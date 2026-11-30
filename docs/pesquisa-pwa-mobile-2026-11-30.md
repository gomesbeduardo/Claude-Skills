# Pesquisa PWA e mobile (30/11/2026)

Duas partes: lacunas do PathWise (abaixo) e regras gerais para qualquer projeto (seção 2, quando o segundo pesquisador terminar). Leitura apenas; nada foi testado em aparelho.

## 1. PathWise: lacunas por prioridade

Base: plataforma_financeiro, `staging` local em f0ba49b (o relatório chamou de main por engano), atrás da `origin/staging` cedfc1f. Conferido depois na `origin/staging`: o Valor não foca sozinho em tela de toque (003-1 R-09), já existe voltar dentro do app (emenda de 23/11), e o manifest omite `theme_color` com `background_color` escuro. Correções postadas nas issues #149, #152, #153 e #154; #150, #151, #155, #25 e #26 seguem válidas. Caminhos relativos a `apps/web/`. DS = design system no Claude Design, versão 63.

### P1
1. **Botão Enviar atrás do teclado no Lançar** (S/M). O Enviar fica `sticky` acima da TabBar (`src/app/(app)/lancar/formulario-lancamento.tsx:500`), a TabBar é `fixed bottom-0` (`src/components/pathwise/navigation.tsx:53`) e o campo Valor abre o teclado na hora (`autoFocus`, linha 363). O DS e um comentário dizem que a barra some com o teclado, mas nenhum código faz isso, e o viewport não tem `interactive-widget`. Desde o Chrome 108, elemento `fixed` pode ficar coberto pelo teclado (https://developer.chrome.com/blog/viewport-resize-behavior). Testar no PWA instalado antes de corrigir. Correção provável: esconder a TabBar quando o `visualViewport` encolhe e prender o Enviar acima do teclado.
2. **Contradição entre DS e spec sobre valor no push** (S). `03-diretrizes.md` do DS mostra "R$ 2.240,63. Faltam R$ 740,63." no corpo do push; a spec 006-3 R-13 (decidida em 17/11) proíbe valor na tela bloqueada. A spec está certa; corrigir o texto do DS para o Claude Design não gerar tela nova com valor.
3. **Sem "ocultar valores" e sem cobertura no seletor de apps** (M). A trava existe (`src/lib/trava-cliente.ts`: abre travado, trava após 300 s em segundo plano e em 401), mas até 5 min o app volta aberto e o instantâneo do seletor mostra saldos. Prática de apps de banco: ocultar saldo com um toque, lembrado. Sugestão: ocultar valores em P1, cobrir o conteúdo no `visibilitychange` em P2 (o iOS pode tirar o instantâneo antes; não verificado).
4. **Fila offline, push no service worker e cache essencial ainda não existem** (L). `public/sw.js` tem 68 linhas sem `push`, `notificationclick` nem badge; `tela-offline.tsx` tem `temCredencial: false` fixo; não há IndexedDB de fila, `setAppBadge` nem `storage.persist`. As specs 005 e 006 cobrem tudo; é entrega pendente, não pesquisa. A promessa "rápido no celular, também sem sinal" (`docs/produto/visao.md:22`) ainda não vale.

### P2
5. **Voltar do Android com gaveta ou folha aberta** (S/M). Nenhum `popstate` no código; depende do Base UI. Testar no aparelho.
6. **Manifest sem `screenshots`, sem `display_override`, cor de fundo só clara** (S). No tema escuro a abertura no Android deve piscar claro (inferência). `screenshots` habilita a instalação rica no Chrome (regra de tamanho não verificada).
7. **Sem `navigator.storage.persist()`** (S). Chamar no primeiro item da fila. O WebKit concede por heurística que inclui ser app da Tela de Início (https://webkit.org/blog/14403/updates-to-storage-policy/).
8. **Lançamento rápido: Enviar depois de uns 7 campos** (M). Já há foco no valor, conta padrão e categoria sugerida. Prática: valor, categoria e salvar na primeira dobra, o resto recolhido; lembrar a última categoria e conta (não verificado se já lembra).
9. **Desfazer sem fila** (S). O DS já adota desfazer em vez de confirmar (toast de 8 s); sem a fila, desfazer offline não existe.
10. **Estorno e teclado decimal** (S). O teclado decimal do iOS não tem menos (não verificado); o estorno usa flag `refund`, então conferir que nada depende de digitar o sinal.

### P3
11. Sem `apple-touch-startup-image`; o resto da configuração iOS está correto.
12. `orientation: "portrait"` fixo impede tablet e desktop; avaliar.
13. Badge no ícone: spec 006-4 cobre; falta implementar.
14. Tab bar com 5 itens e rótulos de uma palavra, dentro do padrão; Pendentes fica em Mais, compensado pela faixa na Início.
15. Regras de BCB e Febraban não se aplicam enquanto não houver Pix no app.

### Já está bom
Dinheiro com `R$` e espaço não separável, menos tipográfico além da cor, centavos inteiros e `tabular-nums`; `dvh`, safe areas e `overscroll-contain`; atualização do PWA por toque, sem `skipWaiting` automático; manifest com `id`, ícones maskable e monochrome, atalhos e `beforeinstallprompt`; regras de push na spec (permissão após toque, sem valor no corpo, sem perguntar de novo); trava com passkey; movimento reduzido; `inputMode="decimal"` e `enterKeyHint` no valor.

### Não verificado
Teclado e `sticky` no PWA instalado, Voltar do Android, instantâneo do seletor de apps, `persist()` concedido, requisitos de `screenshots`, texto da HIG e da LGPD, práticas dos apps de banco (conhecimento geral).

## 2. Regras gerais de PWA e mobile

Força: N norma/spec, P pesquisa, C prática convergente, O opinião de um autor. "De memória" = fonte não aberta nesta rodada. Não repete as 44 regras aprovadas.

### Dez primeiras
R3 id e escopo estáveis; R9 detectar standalone por display-mode; R12 voltar e atualizar dentro do app; R17 dvh/svh e teclado sem esconder o botão principal; R21 viewport-fit=cover com insets fora do padding de quem rola; R23 abas inferiores de 3 a 5 com rótulo; R27 estado offline e fila visíveis; R30 aviso de nova versão em vez de skipWaiting cego; R31 a R33 permissão de push depois do valor, com gesto; R11/R33/R43 iOS limitado (sem beforeinstallprompt, push só instalado, sem vibração).

### A. Instalação e identidade
- R1 Critérios de instalação no Chrome: nome, ícones 192 e 512, start_url, display, HTTPS, algum engajamento. N. https://web.dev/articles/install-criteria
- R2 `screenshots` e `description` para a instalação rica (só Chromium). N/C.
- R3 `id` explícito e `scope` que contém o start_url; sem id, mudar a URL vira outro app. N (derivação de memória). iOS 16.4+ aceita id.
- R4 `display_override` com fallback e `display: standalone`. N. iOS troca minimal-ui por navegador. https://firt.dev/notes/pwa-ios/
- R5 Ícones `any`, `maskable` (com zona segura) e `monochrome` em entradas separadas; iOS usa `apple-touch-icon`. N/C.
- R6 theme-color por tema com `<meta name="theme-color" media="(prefers-color-scheme: dark)">`; o manifest só tem uma cor. N.
- R7 `background_color` igual ao fundo da primeira tela; iOS só tem splash por `apple-touch-startup-image`. N.
- R8 Atalhos só para 2 a 4 tarefas reais. N (limite de memória).
- R9 Detectar instalado com `matchMedia('(display-mode: standalone)')`. N. https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/display-mode
- R10 Convite de instalação: guardar o `beforeinstallprompt`, mostrar depois de sinal de interesse, fora do fluxo, lembrar a recusa. N/C. https://web.dev/articles/promote-install
- R11 iOS não tem o evento: cartão próprio ensinando Compartilhar > Adicionar à Tela de Início, só no Safari fora do standalone. N (iOS 26 detalhes a conferir).

### B. Modo standalone
- R12 Sem barra do navegador, o app precisa de voltar e atualizar próprios. C (sem fonte que meça).
- R13 Voltar do Android segue o history: cada tela é uma entrada, modal fecha no voltar. N (Android) e inferência para web. https://developer.android.com/design/ui/mobile/guides/patterns/predictive-back
- R14 `overscroll-behavior` no body: com refresh próprio, desligar o do navegador. N.
- R15 Links externos saem do escopo de forma previsível; no iOS abrem navegador embutido. N.
- R16 `-webkit-touch-callout: none`, tap-highlight e `user-select: none` só em botões e abas, nunca no conteúdo. O (propriedade não padrão).

### C. Viewport e teclado
- R17 `dvh` acompanha as barras, `svh` nunca fica atrás delas, `lvh` para fundo; não animar com dvh. N. https://web.dev/blog/viewport-units
- R18 `interactive-widget` no meta viewport; padrão em Safari iOS e Chrome Android 108+ deixa `fixed` atrás do teclado. N; o iOS ignora a chave. https://developer.chrome.com/blog/viewport-resize-behavior
- R19 VirtualKeyboard API só como extra no Chromium. N, experimental.
- R20 Campo focado e botão principal visíveis com teclado aberto; `enterkeyhint`, `scroll-margin`. C (de memória). Testar no iPhone SE.
- R21 `viewport-fit=cover` e `env(safe-area-inset-bottom)` em `bottom` ou margem, nunca em padding de contêiner que rola; `max()` para margem base. N. https://developer.chrome.com/docs/css-ui/edge-to-edge
- R22 Nada tocável sob as barras ou áreas de gesto do sistema; evitar arrastar nas bordas laterais. N (Android 15), inferência para web.

### D. Navegação
- R23 Abas inferiores com 3 a 5 destinos e rótulo. N/P. https://www.nngroup.com/articles/mobile-navigation-patterns/
- R24 Hambúrguer esconde opções; só para itens raros. P.
- R25 Ações frequentes embaixo, ao alcance do polegar. P antiga (Hoober 2016) e C; guia, não lei. https://www.smashingmagazine.com/2016/09/the-thumb-zone-designing-for-mobile-users/
- R26 Adaptar pela largura da janela, não pelo aparelho (container queries). N (Android).
- Sem fonte primária nesta rodada: bottom sheet vs modal vs tela cheia, FAB, gestos de swipe.

### E. Offline e dados
- R27 Mostrar conexão e o que está pendente; fila local, UI otimista com reversão, conflito com escolha. C. iOS não tem Background Sync: a fila roda com o app aberto. https://web.dev/learn/pwa/offline-data
- R28 Cache Storage para recursos, IndexedDB para dados, localStorage só para valores simples. N.
- R29 `navigator.storage.persist()` e `persisted()` para dado que não pode sumir; no iOS, app da Tela de Início fica fora da limpeza de 7 dias. N (conferir versões). https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/
- R30 Sem `skipWaiting()` cego: aviso de nova versão e recarga por toque; `registration.update()` periódico. N/C. https://developer.chrome.com/docs/workbox/service-worker-lifecycle

### F. Notificações, badge e compartilhar
- R31 Pedir permissão de push só quando o benefício é óbvio, nunca no carregamento. P/C. https://web.dev/articles/push-notifications-permissions-ux
- R32 Dupla permissão: diálogo próprio primeiro, depois o do navegador; interruptor nas configurações. C.
- R33 iOS: push só no app instalado (16.4+) e com gesto direto. N. https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/
- R34 Declarative Web Push (iOS 18.4) quando não precisar de service worker. N. https://webkit.org/blog/16535/meet-declarative-web-push/
- R35 `setAppBadge(n)` só para o que pede ação; iOS só instalado e com permissão. N.
- R36 `navigator.share()` com clique e `canShare()` antes. N.

### G. Desempenho percebido
- R37 INP bom até 200 ms, ruim acima de 500 ms. N. https://web.dev/articles/inp
- R38 `touch-action: manipulation` em controles; nunca `none` em conteúdo. N (suporte no Safari com discordância entre fontes).
- R39 View Transitions como melhoria progressiva, respeitando movimento reduzido. N. https://developer.chrome.com/docs/web-platform/view-transitions
- R40 Listeners de scroll e toque passivos. De memória.

### H. Acessibilidade e háptico
- R41 Texto em rem e sem altura fixa, para o tamanho de fonte do sistema e o zoom de 200%. N (WCAG 1.4.4).
- R42 `prefers-reduced-transparency` troca vidro por fundo sólido. N, experimental.
- R43 `navigator.vibrate()` só no Android; nunca como único sinal. N.

### Skills prontas
| repositório | licença | o que aproveitar |
|---|---|---|
| ehmo/platform-design-skills | MIT | regras de navegação e alvos por plataforma (não copiar o PDF da HIG) |
| android/skills (`adaptive`) | Apache-2.0 | ideias de layout por tamanho de janela (é Compose) |
| secondsky/claude-skills (`progressive-web-app`) | MIT | checklist de cache e offline; ler antes |
| curiositech/some_claude_skills (`pwa-expert`) | MIT | tabela de estratégias de cache; mistura skipWaiting com aviso |
| hamen/material-3-skill | MIT | auditoria de conformidade Material 3 |
| ivan-magda/mobile-design-skills | MIT | só ideias, pouca tração |
| davila7/claude-code-templates | MIT | catálogo; conteúdo não lido |
Descartado: jwynia/agent-skills (sem licença).

### Lacunas
HIG da Apple e Material 3 não carregaram (sheets, FAB, gestos, Dynamic Type sem fonte primária); tabelas de compatibilidade da MDN não vieram; firt.dev veio por resumo, conferir versões do iOS 26; nenhum fórum consultado.
