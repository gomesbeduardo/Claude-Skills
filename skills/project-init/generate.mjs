#!/usr/bin/env node
// Montagem determinística do output da skill project-init.
// A entrevista (SKILL.md) coleta as respostas; este script escreve os arquivos —
// o agente fica só com o juízo (conduzir o grill, curar CLAUDE.md/SETUP-CHECKLIST.md,
// autorar o glossário e o ADR de INIT).
//
//   node generate.mjs --toggles '{"auth":true,"rbac":true}' --out <dir-do-projeto> \
//     --app-name meu-app [--deploy-provider Coolify] \
//     [--entity pedido] [--roles 'ADMIN,CLIENTE'] \
//     [--purpose 'Uma frase sobre o que o produto é e pra quem.']
//
// --purpose é cidadão de primeira classe (todo projeto tem um "o quê / pra quem", vindo do grill).
// --entity/--roles são substituições COSMÉTICAS OPCIONAIS dos exemplos de código (<entity>/<Entity>,
// <ROLE_A>/<ROLE_B>) — não definem o domínio. O domínio real (glossário) é autorado pelo agente em
// docs/agents/domain-vocabulary.md a partir do grill; não há mais flag privilegiada de "money".
//
// Escreve no --out: docs/agents/*.md + AGENTS.md + docs/adr/0001-init.md (stub) + docs/specs/README.md,
// docs/adr/README.md e .github/pull_request_template.md (de templates/) (+ LESSONS.md stub
// se o toggle agent-tooling estiver ativo). NÃO escreve CLAUDE.md nem SETUP-CHECKLIST.md, e NÃO
// preenche o glossário nem o corpo do ADR — esses exigem curadoria/juízo do agente; pra isso, imprime
// no stdout as travas candidatas (com ponteiro pro arquivo/seção de origem) e os arquivos emitidos.
import { readFileSync, writeFileSync, readdirSync, statSync, mkdirSync, existsSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { pathToFileURL } from 'node:url'
import { execFileSync } from 'node:child_process'
import { parseArgs } from 'node:util'

const DIR = new URL('.', import.meta.url).pathname
const GLOBALS = new Set(['<app-name>', '<deploy-provider>'])

export const manifest = JSON.parse(readFileSync(join(DIR, 'manifest.json'), 'utf8'))

function walk(dir) {
  const found = []
  for (const e of readdirSync(dir)) {
    const p = join(dir, e)
    if (statSync(p).isDirectory()) found.push(...walk(p))
    else if (e.endsWith('.md')) found.push(p)
  }
  return found
}

export function loadModules() {
  const mods = {}
  for (const f of walk(join(DIR, 'sections'))) {
    const raw = readFileSync(f, 'utf8')
    const m = raw.match(/^---\n([\s\S]*?)\n---\n/)
    const fm = {}
    for (const line of m[1].split('\n')) {
      const kv = line.match(/^(\w+):\s*(.*)$/)
      if (kv) fm[kv[1]] = kv[2].trim()
    }
    const ph = (fm.placeholders || '[]')
      .replace(/^\[/, '')
      .replace(/\]$/, '')
      .split(',')
      .map((s) => s.trim().replace(/^"|"$/g, ''))
      .filter(Boolean)
    mods[fm.id] = {
      title: fm.title.replace(/^"|"$/g, ''),
      doc: fm.doc,
      body: raw.slice(m[0].length).trim(),
      domainPh: ph.filter((x) => !GLOBALS.has(x)),
      travas: fm.travas ? fm.travas.split(' | ').map((s) => s.trim()) : [],
      decisoes: fm.decisoes ? fm.decisoes.split(' | ').map((s) => s.trim()) : [],
    }
  }
  return mods
}

// roda o assemble real (única fonte do fecho de toggleDeps) e devolve as linhas file: + os toggles ativos
export function assemble(togglesJson) {
  const out = execFileSync('node', [join(DIR, 'validate.mjs'), 'assemble', togglesJson], { encoding: 'utf8' })
  const lines = out.split('\n')
  const toggleLine = lines.find((l) => l.startsWith('toggles: '))
  return {
    files: lines
      .filter((l) => l.startsWith('file: '))
      .map((l) => {
        const [docname, rawIds] = l.slice('file: '.length).split(' <- ')
        return { docKey: docname.slice(0, -3), ids: rawIds.split(' ') }
      }),
    forced: lines.filter((l) => l.startsWith('deps: ')),
    enabledToggles: new Set(toggleLine ? toggleLine.slice('toggles: '.length).trim().split(' ') : []),
  }
}

// ---------------------------------------------------------------------------
// payload — os arquivos .claude/** que o projeto-alvo recebe prontos.
//
// A doc gerada NOMEIA esses artefatos (review agents, /review-pr, skills locais). Descrever sem
// entregar é o que produzia doc órfã: o texto afirmava que existiam e ninguém os criava. Então
// eles moram aqui como arquivo real, versionado junto da seção que os documenta, e são copiados.
//
// Três tipos de lacuna no corpo do payload:
//   {{SLOT}}            — computada aqui, deterministicamente. Nunca sobrevive ao generate.
//   {{#toggle}}..{{/}}  — bloco condicional: fica se o toggle está ativo, sai se não.
//   {{TODO:nome}}       — autorada pelo agente no Ato 5 (exige o grill). Sobrevive ao generate
//                         de propósito, e o `check-output` FALHA se ainda estiver lá no fim.
// ---------------------------------------------------------------------------

// remove blocos {{#toggle}}...{{/toggle}} de toggle inativo; desembrulha os de toggle ativo
function applyConditionals(text, enabledToggles) {
  // repete até estabilizar: bloco de forja ({{#gitlab}}) pode estar aninhado num de toggle ({{#quality}})
  let prev
  do {
    prev = text
    text = text.replace(/\{\{#([\w-]+)\}\}\n?([\s\S]*?)\{\{\/\1\}\}\n?/g, (_m, toggle, inner) =>
      enabledToggles.has(toggle) ? inner : ''
    )
  } while (text !== prev)
  return text
}

// produz [{ path, content, todos }] pros arquivos de payload cujos toggles estão TODOS ativos
export function renderPayload({ enabledToggles, appName, baseBranch, mainBranch, forge = 'github' }) {
  const payload = manifest.payload || {}
  const reviewers = manifest.reviewers || {}

  const active = Object.entries(payload).filter(([, meta]) => meta.toggles.every((t) => enabledToggles.has(t)))

  // /review-pr precisa saber quais reviewers de fato existem neste projeto — a lista vem
  // do payload ativo, não de uma lista fixa. rbac off ⇒ o comando não cita rbac-reviewer.
  const activeReviewers = active.filter(([p]) => p in reviewers).map(([p]) => reviewers[p])
  const reviewerNames = activeReviewers.map((line) => line.split(' — ')[0])

  const slots = {
    // <app-name> é o placeholder global já usado nos corpos de módulo — o payload usa o
    // mesmo, pra não haver dois sistemas de substituição pro mesmo dado
    '<app-name>': appName,
    '{{BASE_BRANCH}}': baseBranch,
    '{{MAIN_BRANCH}}': mainBranch,
    '{{REVIEWERS_LIST}}': activeReviewers.map((l) => `- \`${l.split(' — ')[0]}\` — ${l.split(' — ')[1]}`).join('\n'),
    '{{REVIEWERS_ASSESSMENT}}': reviewerNames.map((n) => `- ${n.replace(/-reviewer$/, '')}: APPROVED | BLOCKED | NEEDS_DISCUSSION`).join('\n'),
  }

  const out = []
  for (const [relPath] of active) {
    let content = readFileSync(join(DIR, 'payload', relPath), 'utf8')
    // blocos {{#github}}/{{#gitlab}} entram como se a forja fosse um toggle; depois, os termos de PR→MR
    content = forgeWords(applyConditionals(content, new Set([...enabledToggles, forge])), forge)
    for (const [slot, value] of Object.entries(slots)) content = content.replaceAll(slot, value)
    const todos = [...content.matchAll(/\{\{TODO:([\w-]+)\}\}/g)].map((m) => m[1])
    out.push({ path: join('.claude', applySlotsToPath(relPath, slots)), content, todos })
  }
  return out
}

function applySlotsToPath(relPath, slots) {
  let p = relPath
  for (const [slot, value] of Object.entries(slots)) if (p.includes(slot)) p = p.replaceAll(slot, value)
  return p
}

const NOTE_PH = '> Placeholders de domínio são literais de propósito — ver convenção em AGENTS.md.'
const NOTE_OPS_GITLAB =
  '> **Atenção — forja GitLab:** o CI e o deploy descritos neste arquivo foram gerados para **GitHub Actions** (`.github/workflows/**`, comandos `gh`). Este projeto está no GitLab: porte os workflows para `.gitlab-ci.yml` antes de usar; até lá, trate os blocos de workflow e os comandos `gh` daqui como referência, não como configuração pronta.'
const NOTE_VIVA =
  '> Doc viva: os blocos de código são exemplos de nascimento — quando o código real existir no repo, substitua cada um por ponteiro (arquivo:linha ou § de doc) na primeira edição que tocar a seção. Código em doc envelhece; código vivo no repo não.'

// produz [{ path, content }] — docs/agents/*.md + AGENTS.md — com substituições aplicadas
export function renderFiles({ files, mods, subs, appName, purpose, forge = 'github' }) {
  const docs = manifest.docs
  const apply = (text) => {
    for (const [ph, value] of Object.entries(subs)) text = text.replaceAll(ph, value)
    return text
  }
  const out = []
  for (const { docKey, ids } of files) {
    let body = ids.map((i) => apply(mods[i].body)).join('\n\n')
    // forja: blocos {{#github}}/{{#gitlab}} em todo doc; troca de termos (PR→MR) em todos MENOS o
    // 'ops' — CI/deploy gerados são GitHub Actions e não podem ser reescritos às cegas pra GitLab
    body = applyConditionals(body, new Set([forge]))
    if (docKey !== 'ops') body = forgeWords(body, forge)
    let head = `# ${docs[docKey]}\n`
    if (docKey === 'ops' && forge === 'gitlab') head += `\n${NOTE_OPS_GITLAB}\n`
    if (body.includes('<') && ids.some((i) => mods[i].domainPh.some((ph) => body.includes(ph)))) head += `\n${NOTE_PH}\n`
    if (body.includes('```')) head += `\n${NOTE_VIVA}\n`
    out.push({ path: `docs/agents/${docKey}.md`, content: head + '\n' + body + '\n' })
  }

  const bullets = files
    .map(({ docKey, ids }) => `- [${docs[docKey]}](docs/agents/${docKey}.md) — ${ids.map((i) => apply(mods[i].title)).join(' · ')}`)
    .join('\n')
  const purposeBlock = purpose ? `\n${purpose}\n` : ''
  out.push({
    path: 'AGENTS.md',
    content: `# AGENTS.md — ${appName}
${purposeBlock}
Índice da doc canônica, que mora em arquivos próprios sob \`docs/agents/\` — cada um
carrega só quando a tarefa precisa dele.

> **Filosofia desta doc**: conceitos e decisões com ponteiros pro código real. Os blocos de
> exemplo são sementes do nascimento do projeto — convergem pra ponteiros conforme o código
> real aparece (ver "Pós-primeira-feature" no SETUP-CHECKLIST.md).

> Gerado pela skill project-init. Placeholders de domínio (\`<ROLE_A>\`, \`<ROLE_B>\`, \`<entity>\`, etc.) ficam
> literais de propósito — substitua pelos termos reais do domínio deste projeto antes de usar em produção.

## Índice

${bullets}
`,
  })
  return out
}

const LESSONS_STUB = `# LESSONS.md

Cronológico, mais recente no topo. Erro que custou tempo (>30min) vira entrada:
data, contexto, regra a aplicar. Lição recorrente sobe pra trava no CLAUDE.md.

---
`

const ADR_STUB = `# ADR 0001 — Decisões de nascimento do projeto

> Status: aceito · Data: (preencher).
> Registra O QUE e POR QUE foi decidido no init — grill de descoberta (Ato 1) + toggles (Ato 2).
> Preenchido pelo agente a partir do grill. NÃO é um template de campos fixos: registrar só o que
> é verdade neste projeto; remover seções que não se aplicam, adicionar as que faltarem.

## Contexto

(O que é o produto, pra quem, o problema que resolve — 2-4 frases do grill.)

## Decisões de toggle (o que ficou ON/OFF e por quê)

(Uma linha por decisão relevante: toggle, ON/OFF, e a razão derivada do grill.
 Ex.: "filas in-app: OFF — o trabalho assíncrono vive num orquestrador externo, não no repo.")

## Domínio e linguagem

(Os termos centrais que o grill fixou — ver docs/agents/domain-vocabulary.md — e as distinções
 que importam, ex.: o que é entidade armazenada vs. deliverable/conceito agregado.)

## Restrições e invariantes de nascimento

(Regras arquiteturais que saíram do grill e viraram trava — ex.: quem pode escrever no banco,
 fronteiras de integração externa, forma da autenticação.)

## Fora de escopo (por ora)

(O que o produto explicitamente NÃO é agora — pra evitar retrabalho e escopo à deriva depois.)
`

// Arquivos fora de .claude/ que todo projeto novo ganha, copiados de templates/ (que espelha
// o projeto-alvo). Não cabem no payload (prefixo fixo .claude/). Mesmas regras do ADR de INIT:
// só no init completo (não em --payload-only), a guarda de docs/agents sem --force já barra
// regerar, e nunca sobrescrevem um arquivo que já existe (o projeto costuma editar os três).
export const TEMPLATE_FILES = ['docs/specs/README.md', 'docs/adr/README.md', '.github/pull_request_template.md']
export const GITLAB_MR_TEMPLATE = '.gitlab/merge_request_templates/Default.md'

// Forja (github | gitlab). O texto-fonte é escrito pra GitHub. O que muda de verdade entre as
// forjas (comandos, flags, campos de JSON) é escrito À MÃO em blocos {{#github}}…{{/github}} e
// {{#gitlab}}…{{/gitlab}} nas fontes. Aqui fica só a troca LEXICAL segura, no output não-CI:
// caminho do template, "pull request"→"merge request" e PR→MR com o gênero certo (MR é masculino).
// O nome do agente "PR reviewer" e do hook pr-revisao.sh não mudam.
const ART = {
  a: 'o', da: 'do', na: 'no', pela: 'pelo', uma: 'um', esta: 'este', nesta: 'neste', essa: 'esse', nessa: 'nesse',
  mesma: 'mesmo', outra: 'outro', toda: 'todo', cada: 'cada', 'à': 'ao', pra: 'pro', para: 'para',
  as: 'os', das: 'dos', nas: 'nos', pelas: 'pelos', umas: 'uns', várias: 'vários', todas: 'todos', outras: 'outros', mesmas: 'mesmos',
}
export function forgeWords(text, forge) {
  if (forge !== 'gitlab') return text
  const KEEP = '\u0000PRREV\u0000'
  return text
    .replaceAll('PR reviewer', KEEP)
    .replaceAll('.github/pull_request_template.md', GITLAB_MR_TEMPLATE)
    .replace(/(^|[^\p{L}])(a|da|na|pela|uma|esta|nesta|essa|nessa|mesma|outra|toda|cada|à|as|das|nas|pelas|umas|várias|todas|outras|mesmas)(\s+)PR(s?)\b/giu, (m, pre, art, sp, pl) => {
      let w = ART[art.toLowerCase()] ?? art
      if (art[0] !== art[0].toLowerCase()) w = w[0].toUpperCase() + w.slice(1)
      return `${pre}${w}${sp}MR${pl}`
    })
    .replace(/\bPR #/g, 'MR !')
    .replace(/\bPRs\b/g, 'MRs')
    .replace(/\bPR\b/g, 'MR')
    .replaceAll('pull request', 'merge request')
    .replaceAll(KEEP, 'PR reviewer')
}

function main() {
  const { values: args } = parseArgs({
    options: {
      toggles: { type: 'string' },
      out: { type: 'string' },
      'app-name': { type: 'string' },
      'deploy-provider': { type: 'string' },
      entity: { type: 'string' },
      roles: { type: 'string' },
      purpose: { type: 'string' },
      force: { type: 'boolean' },
      // forja do repositório: github (padrão) ou gitlab — troca PR/gh por MR/glab e o caminho do template
      forge: { type: 'string' },
      // retrofit: emite SÓ o .claude/** e não toca em docs/AGENTS/ADR/LESSONS. Existe pra
      // projeto gerado por versão anterior da skill, que já tem a doc curada (e editada à
      // mão no Ato 4) mas nasceu sem o payload — regenerar tudo apagaria a curadoria.
      'payload-only': { type: 'boolean' },
    },
  })
  if (!args.toggles || !args.out || !args['app-name']) {
    console.error('uso: node generate.mjs --toggles <json> --out <dir> --app-name <nome> [opções — ver header]')
    process.exit(1)
  }

  const forge = args.forge || 'github'
  if (!['github', 'gitlab'].includes(forge)) {
    console.error(`--forge deve ser github ou gitlab (recebido: ${forge})`)
    process.exit(1)
  }
  const subs = { '<app-name>': args['app-name'] }
  if (args['deploy-provider']) subs['<deploy-provider>'] = args['deploy-provider']
  if (args.entity) {
    subs['<entity>'] = args.entity.toLowerCase()
    subs['<Entity>'] = args.entity[0].toUpperCase() + args.entity.slice(1)
  }
  if (args.roles) {
    const roles = args.roles.split(',').map((s) => s.trim()).filter(Boolean)
    if (roles[0]) subs['<ROLE_A>'] = roles[0]
    if (roles[1]) subs['<ROLE_B>'] = roles[1]
    // substituição cosmética dos exemplos: papéis além dos dois primeiros e o glossário real
    // são autorados pelo agente no domain-vocabulary.md a partir do grill (ver SKILL.md § Output)
  }

  const mods = loadModules()
  const { files, forced, enabledToggles } = assemble(args.toggles)
  const rendered = renderFiles({
    files,
    mods,
    subs,
    appName: args['app-name'],
    purpose: args.purpose,
    forge,
  })

  // sem ci-cd não existe fluxo feature→staging→main: a base de branch é a própria default
  const mainBranch = 'main'
  const baseBranch = enabledToggles.has('ci-cd') ? 'staging' : mainBranch
  const payloadFiles = renderPayload({
    enabledToggles,
    appName: args['app-name'],
    baseBranch,
    mainBranch,
    forge,
  })

  const payloadOnly = args['payload-only']

  // guarda contra sobrescrever revisões da entrevista de aprofundamento:
  // regenerar apaga edições feitas nos docs — exigir --force explícito
  const targetDocs = join(args.out, 'docs', 'agents')
  if (!payloadOnly && !args.force && existsSync(targetDocs) && readdirSync(targetDocs).some((f) => f.endsWith('.md'))) {
    console.error(`${targetDocs} já tem docs gerados — regenerar sobrescreve edições da revisão. Use --force se for intencional (e refaça as edições depois), ou --payload-only pra emitir só o .claude/**.`)
    process.exit(1)
  }

  // mesma guarda pro payload: .claude/** costuma ser customizado depois do init, e
  // regenerar em cima apagaria a customização em silêncio
  const alreadyThere = payloadFiles.filter(({ path }) => existsSync(join(args.out, path)))
  if (!args.force && alreadyThere.length) {
    console.error(
      `já existem no alvo (regenerar sobrescreve customização):\n${alreadyThere.map((f) => `  ${f.path}`).join('\n')}\nUse --force se for intencional.`
    )
    process.exit(1)
  }

  if (!payloadOnly) {
    mkdirSync(targetDocs, { recursive: true })
    for (const { path, content } of rendered) writeFileSync(join(args.out, path), content)
  }

  for (const { path, content } of payloadFiles) {
    mkdirSync(join(args.out, dirname(path)), { recursive: true })
    writeFileSync(join(args.out, path), content)
  }

  const activeIds = files.flatMap((f) => f.ids)
  if (!payloadOnly) {
    if (activeIds.includes('agent-workflow') && !existsSync(join(args.out, 'LESSONS.md')))
      writeFileSync(join(args.out, 'LESSONS.md'), LESSONS_STUB)

    // ADR de INIT — stub sempre (corpo preenchido pelo agente no Ato 5, a partir do grill).
    // Não sobrescreve um ADR já preenchido.
    const adrPath = join(args.out, 'docs', 'adr', '0001-init.md')
    if (!existsSync(adrPath)) {
      mkdirSync(join(args.out, 'docs', 'adr'), { recursive: true })
      writeFileSync(adrPath, ADR_STUB)
    }
  }

  // processo de spec, índice de ADR e modelo de PR/MR. Sem --force não sobrescreve o que já
  // existe (e diz que manteve); com --force sobrescreve, coerente com os docs/agents.
  const templatesWritten = []
  const templatesKept = []
  if (!payloadOnly) {
    for (const rel of TEMPLATE_FILES) {
      const destRel = forge === 'gitlab' && rel === '.github/pull_request_template.md' ? GITLAB_MR_TEMPLATE : rel
      const dest = join(args.out, destRel)
      if (existsSync(dest) && !args.force) {
        templatesKept.push(destRel)
        continue
      }
      mkdirSync(dirname(dest), { recursive: true })
      const raw = readFileSync(join(DIR, 'templates', rel), 'utf8')
      writeFileSync(dest, forgeWords(applyConditionals(raw, new Set([forge])), forge))
      templatesWritten.push(destRel)
    }
  }

  // GitLab + CI: os módulos de CI/deploy (doc ops) são GitHub Actions e não são reescritos
  if (forge === 'gitlab' && files.some((f) => f.docKey === 'ops')) {
    console.log('AVISO (forja GitLab): o CI e o deploy gerados em docs/agents/ops.md são GitHub Actions (.github/workflows/**, gh).')
    console.log('  Eles NÃO foram convertidos: porte-os para .gitlab-ci.yml. O ops.md gerado leva uma nota no topo dizendo o mesmo.')
  }

  for (const f of forced) console.log(f)
  console.log(`escritos em ${args.out}${payloadOnly ? ' (payload-only — docs intocados)' : ''}:`)
  if (!payloadOnly) for (const { path } of rendered) console.log(`  ${path}`)
  for (const { path } of payloadFiles) console.log(`  ${path}`)
  if (!payloadOnly) {
    console.log('  docs/adr/0001-init.md (stub — preencher a partir do grill)')
    for (const rel of templatesWritten) console.log(`  ${rel}`)
    for (const rel of templatesKept) console.log(`  mantido (já existe): ${rel}`)
    if (activeIds.includes('agent-workflow')) console.log('  LESSONS.md (stub)')
  }

  // lacunas do payload que EXIGEM o grill — o agente preenche no Ato 5 e o
  // `check-output` falha se alguma sobreviver, então isto não é opcional.
  const pending = payloadFiles.filter((f) => f.todos.length)
  if (pending.length) {
    console.log('\nlacunas do payload a preencher no Ato 5 (check-output falha se sobrarem):')
    for (const { path, todos } of pending)
      for (const t of todos) console.log(`  - {{TODO:${t}}}  → ${path}`)
  }
  // travas e decisões alimentam os Atos 4/5 de um init completo — em retrofit de payload
  // o CLAUDE.md do projeto já existe e foi curado, então imprimir seria ruído
  if (payloadOnly) return
  const apply = (t) => Object.entries(subs).reduce((acc, [ph, v]) => acc.replaceAll(ph, v), t)
  console.log('\ntravas candidatas (curar no CLAUDE.md — dedup + dispensadas no Ato 4):')
  for (const id of activeIds)
    for (const t of mods[id].travas) console.log(`  - ${forgeWords(apply(t), forge)}  → docs/agents/${mods[id].doc}.md § ${mods[id].title}`)
  console.log('\ndecisões de aprofundamento (perguntar uma a uma; "manter default" não gera edição):')
  for (const id of activeIds)
    for (const d of mods[id].decisoes) console.log(`  - ${forgeWords(apply(d), forge)}  → docs/agents/${mods[id].doc}.md § ${mods[id].title}`)
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) main()
