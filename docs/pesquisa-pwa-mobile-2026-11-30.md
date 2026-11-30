# Pesquisa PWA e mobile (30/11/2026)

Duas partes: lacunas do PathWise (abaixo) e regras gerais para qualquer projeto (seção 2, quando o segundo pesquisador terminar). Leitura apenas; nada foi testado em aparelho.

## 1. PathWise: lacunas por prioridade

Base: plataforma_financeiro, main f0ba49b, caminhos relativos a `apps/web/`. DS = design system no Claude Design, versão 63.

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

(pendente: segundo pesquisador ainda rodando)
