#!/usr/bin/env node
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const ROOT = new URL('./sections/', import.meta.url).pathname
const PAYLOAD_ROOT = new URL('./payload/', import.meta.url).pathname
const MANIFEST_PATH = new URL('./manifest.json', import.meta.url).pathname
// slots que o generate.mjs sabe preencher — qualquer outro {{X}} no payload é typo
const KNOWN_SLOTS = new Set(['BASE_BRANCH', 'MAIN_BRANCH', 'REVIEWERS_LIST', 'REVIEWERS_ASSESSMENT'])
const FORBIDDEN = /\b(PENDING|ADMIN|ANALYST|CLIENT|paymentBatch|messageSend|projectStage|typeform|n8n|Coolify|your-app)\b/
// blocos {{#github}}/{{#gitlab}}: texto por forja, escolhido pelo generate (--forge), não toggle
const FORGES = new Set(['github', 'gitlab'])
const REQUIRED = ['id', 'title', 'group', 'toggle', 'doc', 'order']
const errors = []

// `ext` filtra por extensão; `''` aceita tudo — o payload/ também carrega config (.json),
// não só .md.
function walk(dir, ext = '.md') {
  const out = []
  for (const e of readdirSync(dir)) {
    const p = join(dir, e)
    if (statSync(p).isDirectory()) out.push(...walk(p, ext))
    else if (e.endsWith(ext)) out.push(p)
  }
  return out
}

function parseFrontmatter(raw, file) {
  const m = raw.match(/^---\n([\s\S]*?)\n---\n/)
  if (!m) { errors.push(`${file}: sem frontmatter`); return null }
  const fm = {}
  for (const line of m[1].split('\n')) {
    const kv = line.match(/^(\w+):\s*(.*)$/)
    if (kv) fm[kv[1]] = kv[2].trim()
  }
  return { fm, body: raw.slice(m[0].length) }
}

const files = walk(ROOT)
const ids = new Set()
const orders = new Set()
const idToFile = {}
const idToOrder = {}
const idToDoc = {}
const depsById = {}
const artefatosById = {}
for (const f of files) {
  const raw = readFileSync(f, 'utf8')
  const parsed = parseFrontmatter(raw, f)
  if (!parsed) continue
  for (const k of REQUIRED) if (!(k in parsed.fm)) errors.push(`${f}: falta '${k}'`)
  if (parsed.fm.id) {
    if (ids.has(parsed.fm.id)) errors.push(`${f}: id duplicado ${parsed.fm.id}`)
    ids.add(parsed.fm.id)
    idToFile[parsed.fm.id] = f
  }
  if (parsed.fm.order) { if (orders.has(parsed.fm.order)) errors.push(`${f}: order duplicado ${parsed.fm.order}`); orders.add(parsed.fm.order) }
  if (parsed.fm.id && parsed.fm.order) idToOrder[parsed.fm.id] = Number(parsed.fm.order)
  if (parsed.fm.id && parsed.fm.doc) idToDoc[parsed.fm.id] = parsed.fm.doc
  if (parsed.fm.requires) {
    const rawRequires = parsed.fm.requires.replace(/^\[/, '').replace(/\]$/, '')
    depsById[parsed.fm.id] = rawRequires.split(',').map((s) => s.trim()).filter(Boolean)
  }
  // `artefatos:` é o contrato anti-órfão: o módulo DECLARA os arquivos .claude/** que o
  // corpo dele promete. O cruzamento contra manifest.payload (abaixo) garante que promessa
  // e entrega andam juntas — descrever um review agent sem entregá-lo passa a ser erro.
  if (parsed.fm.artefatos)
    artefatosById[parsed.fm.id] = parsed.fm.artefatos.split(',').map((s) => s.trim()).filter(Boolean)
  for (const bl of parsed.body.split('\n')) {
    if (FORBIDDEN.test(bl) && !/exemplo:/i.test(bl)) errors.push(`${f}: termo proibido -> ${bl.trim().slice(0,60)}`)
  }
  // blocos condicionais em módulo: só de forja, abertos e fechados em par
  for (const m of parsed.body.matchAll(/\{\{([#/])([\w-]+)\}\}/g))
    if (!FORGES.has(m[2])) errors.push(`${f}: bloco condicional '{{${m[1]}${m[2]}}}' em módulo — só {{#github}}/{{#gitlab}} são permitidos em sections/`)
  for (const fg of FORGES) {
    const open = (parsed.body.match(new RegExp(`\\{\\{#${fg}\\}\\}`, 'g')) || []).length
    const close = (parsed.body.match(new RegExp(`\\{\\{/${fg}\\}\\}`, 'g')) || []).length
    if (open !== close) errors.push(`${f}: {{#${fg}}} aberto ${open}x e fechado ${close}x`)
  }
}

// requires (frontmatter) devem apontar pra ids existentes
for (const [id, reqs] of Object.entries(depsById)) {
  for (const r of reqs) if (!ids.has(r)) errors.push(`${idToFile[id]}: requires '${r}' inexistente`)
}

// cruzamento com manifest.json
let manifest
try {
  manifest = JSON.parse(readFileSync(MANIFEST_PATH, 'utf8'))
} catch (e) {
  errors.push(`manifest.json: erro ao ler/parsear -> ${e.message}`)
  manifest = { canonicalOrder: [], toggles: {}, deps: {} }
}

const canonicalOrder = manifest.canonicalOrder || []
const toggles = manifest.toggles || {}
const deps = manifest.deps || {}
const toggleDeps = manifest.toggleDeps || {}
const docs = manifest.docs || {}
const canonicalSet = new Set(canonicalOrder)

// todo doc de módulo deve estar registrado em manifest.docs (checado antes do assemble pra abortá-lo)
for (const [id, doc] of Object.entries(idToDoc)) {
  if (!(doc in docs)) errors.push(`${idToFile[id]}: doc '${doc}' não está em manifest.docs`)
}

// fecho transitivo de toggleDeps até fixpoint — fonte única, usada pelo assemble e pelo
// check-output (que precisa saber quais toggles ficaram ativos pra saber qual payload exigir)
function closeToggles(requestedNames) {
  const enabled = new Set(requestedNames)
  const forced = new Set()
  let changed = true
  while (changed) {
    changed = false
    for (const t of Array.from(enabled)) {
      for (const r of toggleDeps[t] || []) {
        if (!enabled.has(r)) { enabled.add(r); forced.add(r); changed = true }
      }
    }
  }
  return { enabled, forced }
}

// ---------------------------------------------------------------------------
// payload (.claude/**) — checagem anti-órfão, nos dois sentidos:
//   promessa sem entrega  → módulo declara `artefatos:` que não tem arquivo em payload/
//   entrega sem promessa  → arquivo em payload/ que nenhum módulo documenta
// Ambos são erro. É o que impede a doc de voltar a falar de agent que ninguém criou.
// ---------------------------------------------------------------------------
const payloadReg = manifest.payload || {}
const knownToggleNames = new Set(Object.keys(toggles))

// nome do artefato como a doc o chama: nome da PASTA pra skill (o arquivo é sempre SKILL.md),
// basename pra agent e command. payload/ espelha .claude/, então o 1º segmento é o tipo.
const artefatoName = (relPath) => {
  const parts = relPath.split('/')
  return parts[0] === 'skills' ? parts[1] : parts.pop().replace(/\.md$/, '')
}

let payloadFilesOnDisk = []
try {
  payloadFilesOnDisk = walk(PAYLOAD_ROOT, '').map((p) => p.slice(PAYLOAD_ROOT.length))
} catch {
  if (Object.keys(payloadReg).length) errors.push('manifest.payload tem entradas mas payload/ não existe')
}

for (const rel of payloadFilesOnDisk) {
  if (!(rel in payloadReg)) errors.push(`payload/${rel}: não está em manifest.payload (arquivo que o generate nunca emite)`)
}
for (const [rel, meta] of Object.entries(payloadReg)) {
  if (!payloadFilesOnDisk.includes(rel)) { errors.push(`manifest.payload: '${rel}' sem arquivo em payload/`); continue }
  if (!Array.isArray(meta.toggles) || !meta.toggles.length) { errors.push(`manifest.payload.${rel}: falta 'toggles'`); continue }
  for (const t of meta.toggles)
    if (!knownToggleNames.has(t)) errors.push(`manifest.payload.${rel}: toggle '${t}' inexistente`)

  const body = readFileSync(join(PAYLOAD_ROOT, rel), 'utf8')
  for (const bl of body.split('\n'))
    if (FORBIDDEN.test(bl) && !/exemplo:/i.test(bl)) errors.push(`payload/${rel}: termo proibido -> ${bl.trim().slice(0, 60)}`)

  // todo {{...}} tem que ser slot conhecido, {{TODO:x}}, ou condicional de toggle existente
  for (const m of body.matchAll(/\{\{([^}]+)\}\}/g)) {
    const tok = m[1]
    if (tok.startsWith('TODO:')) continue
    if (tok.startsWith('#') || tok.startsWith('/')) {
      const t = tok.slice(1)
      if (!knownToggleNames.has(t) && !FORGES.has(t)) errors.push(`payload/${rel}: bloco condicional de toggle inexistente '{{${tok}}}'`)
      continue
    }
    if (!KNOWN_SLOTS.has(tok)) errors.push(`payload/${rel}: slot desconhecido '{{${tok}}}' (o generate não sabe preencher)`)
  }
}

// promessa (artefatos:) ↔ entrega (payload/)
const promised = new Set()
for (const [id, names] of Object.entries(artefatosById)) {
  for (const n of names) {
    promised.add(n)
    const hit = Object.keys(payloadReg).find((rel) => artefatoName(rel) === n)
    if (!hit) errors.push(`${idToFile[id]}: artefato '${n}' declarado sem arquivo correspondente em payload/ (doc órfã)`)
  }
}
for (const rel of Object.keys(payloadReg)) {
  const n = artefatoName(rel)
  if (!promised.has(n)) errors.push(`payload/${rel}: nenhum módulo declara '${n}' em 'artefatos:' (payload que a doc não menciona)`)
}

// o toggle do payload tem que estar coberto pelo toggle de algum módulo que o promete —
// senão o artefato é emitido sem a doc que o explica, ou vice-versa
for (const [id, names] of Object.entries(artefatosById)) {
  const modToggle = Object.entries(toggles).find(([, list]) => list.includes(id))?.[0]
  for (const n of names) {
    const rel = Object.keys(payloadReg).find((r) => artefatoName(r) === n)
    if (!rel || !modToggle) continue
    if (!payloadReg[rel].toggles.includes(modToggle))
      errors.push(`payload/${rel}: emitido por [${payloadReg[rel].toggles}] mas documentado pelo módulo '${id}' (toggle '${modToggle}') — doc e artefato podem sair separados`)
  }
}

// comando `assemble`: fecho de dependência toggle-a-toggle + dry-run da montagem final
if (process.argv[2] === 'assemble') {
  // assemble só é confiável sobre módulos/manifest válidos — abortar se o scan achou erro
  if (errors.length) {
    console.error('VALIDATE FAIL (assemble abortado — corrija antes):\n' + errors.join('\n'))
    process.exit(1)
  }
  let requested
  try {
    requested = JSON.parse(process.argv[3] || '{}')
  } catch (e) {
    console.error(`assemble: JSON inválido -> ${e.message}`)
    process.exit(1)
  }

  const knownToggles = new Set(Object.keys(toggles))
  const requestedNames = Object.keys(requested).filter((k) => requested[k])

  for (const t of requestedNames) {
    if (!knownToggles.has(t)) {
      console.error(`assemble: toggle desconhecido -> '${t}'`)
      process.exit(1)
    }
  }

  const { enabled, forced } = closeToggles(requestedNames)

  // core sempre entra + módulos de cada toggle ativo (original ou forçado por fecho)
  const moduleIds = new Set(toggles.core || [])
  for (const t of enabled) for (const id of toggles[t] || []) moduleIds.add(id)

  const ordered = Array.from(moduleIds).sort((a, b) => (idToOrder[a] ?? 0) - (idToOrder[b] ?? 0))

  console.log(ordered.join('\n'))
  // conjunto final de toggles (pedidos + forçados pelo fecho) — o generate usa pra decidir
  // quais arquivos de payload (.claude/**) emitir. O fecho tem fonte única: este comando.
  console.log(`toggles: ${['core', ...Array.from(enabled)].sort().join(' ')}`)
  // agrupamento por arquivo de destino (docs/agents/<doc>.md), na ordem das chaves de manifest.docs;
  // arquivo sem módulo ativo não é emitido
  for (const doc of Object.keys(docs)) {
    const inDoc = ordered.filter((id) => idToDoc[id] === doc)
    if (inDoc.length) console.log(`file: ${doc}.md <- ${inDoc.join(' ')}`)
  }
  for (const t of forced) {
    for (const [source, reqs] of Object.entries(toggleDeps)) {
      if (enabled.has(source) && reqs.includes(t)) console.log(`deps: ${source} forçou ${t}`)
    }
  }
  process.exit(0)
}

// comando `check-output`: verificação ruidosa dos artefatos gerados no projeto-alvo —
// último passo obrigatório da skill; pega link quebrado, placeholder global esquecido
// e artefato faltando que a montagem por agente deixaria passar em silêncio
if (process.argv[2] === 'check-output') {
  if (errors.length) {
    console.error('VALIDATE FAIL (check-output abortado — fonte inválida):\n' + errors.join('\n'))
    process.exit(1)
  }
  const dir = process.argv[3]
  if (!dir) {
    console.error("uso: node validate.mjs check-output <dir-do-projeto> '<togglesJSON>'")
    process.exit(1)
  }
  // os toggles são obrigatórios: sem eles não há como saber QUAL payload deveria ter sido
  // emitido, e a checagem de órfão do lado do output viraria opinião
  let outToggles
  try {
    outToggles = JSON.parse(process.argv[4] || '')
  } catch {
    console.error("uso: node validate.mjs check-output <dir-do-projeto> '<togglesJSON>' <app-name> — toggles e app-name iguais aos passados ao generate")
    process.exit(1)
  }
  // app-name explícito, o MESMO passado ao generate. Não dá pra derivar do header do
  // AGENTS.md: lá mora o título legível ("Dashboard Scoop&Co"), aqui precisa do slug
  // usado no path da skill de TDD ("scoop-dashboard"). São dados diferentes.
  const outAppName = process.argv[5]
  if (!outAppName) {
    console.error("uso: node validate.mjs check-output <dir-do-projeto> '<togglesJSON>' <app-name>")
    process.exit(1)
  }
  const fails = []
  const read = (p) => {
    try {
      return readFileSync(join(dir, p), 'utf8')
    } catch {
      return null
    }
  }

  const agents = read('AGENTS.md')
  if (agents === null) fails.push('AGENTS.md ausente')
  const claude = read('CLAUDE.md')
  if (claude === null) fails.push('CLAUDE.md ausente')
  const checklist = read('SETUP-CHECKLIST.md')
  if (checklist === null) fails.push('SETUP-CHECKLIST.md ausente')
  else if (!checklist.includes('Pós-primeira-feature')) fails.push('SETUP-CHECKLIST.md sem bloco "Pós-primeira-feature"')
  const adr = read(join('docs', 'adr', '0001-init.md'))
  if (adr === null) fails.push('docs/adr/0001-init.md ausente (ADR de INIT — o que e por que foi decidido no nascimento)')

  // arquivos fora de .claude/ que todo projeto novo ganha (emitidos pelo generate: templates/):
  // processo de spec, índice de ADR e modelo de PR. Sem eles o fluxo "spec antes do código"
  // do módulo spec-first aponta pra pasta que não existe.
  const specsReadme = read(join('docs', 'specs', 'README.md'))
  if (specsReadme === null) fails.push('docs/specs/README.md ausente (processo e modelo de spec — módulo spec-first)')
  const adrReadme = read(join('docs', 'adr', 'README.md'))
  if (adrReadme === null) fails.push('docs/adr/README.md ausente (quando criar ADR, modelo e índice)')
  else if (!adrReadme.includes('0001-init')) fails.push('docs/adr/README.md: índice sem a linha do 0001-init')
  // forja inferida pelo caminho do template: GitHub (.github/pull_request_template.md) ou
  // GitLab (.gitlab/merge_request_templates/Default.md). Exatamente um dos dois.
  const ghTpl = read(join('.github', 'pull_request_template.md'))
  const glTpl = read(join('.gitlab', 'merge_request_templates', 'Default.md'))
  const isGitlab = glTpl !== null
  const prTemplate = isGitlab ? glTpl : ghTpl
  if (ghTpl !== null && glTpl !== null) fails.push('template de PR nas duas forjas (.github/pull_request_template.md e .gitlab/merge_request_templates/Default.md) — o projeto tem uma só')
  if (prTemplate === null) fails.push('template de PR ausente: .github/pull_request_template.md (GitHub) ou .gitlab/merge_request_templates/Default.md (GitLab) — padrão de PR do módulo git-workflow/spec-first')
  else {
    const tn = isGitlab ? '.gitlab/merge_request_templates/Default.md' : '.github/pull_request_template.md'
    // as 8 seções do padrão de PR/MR (Contexto, O que mudou, Como testar, Riscos e Revisão o hook global exige)
    for (const s of ['Contexto', 'O que mudou', 'Como testar', 'Evidências', 'Riscos e rollback', 'Fora do escopo', 'Revisão', 'Checklist'])
      if (!new RegExp(`^## ${s}`, 'm').test(prTemplate)) fails.push(`${tn}: sem a seção "## ${s}" (padrão de PR de 8 seções)`)
    if (!/^- PR reviewer \((Fable|Opus)\): \*\*<veredito>\*\*/m.test(prTemplate))
      fails.push(`${tn}: sem a linha "- PR reviewer (Fable|Opus): **<veredito>**" (UM valor em negrito; as opções vão num comentário HTML)`)
    // resumo da Revisão: tabela de achados por gravidade (crítico/alto/médio/baixo), não lista solta
    if (!/^\s*\|\s*#\s*\|\s*Gravidade\s*\|/m.test(prTemplate))
      fails.push(`${tn}: sem a tabela de achados da Revisão (cabeçalho "| # | Gravidade | Eixo | Arquivo:linha | Problema | O que foi feito |")`)
    for (const bl of prTemplate.split('\n'))
      if (FORBIDDEN.test(bl) && !/exemplo:/i.test(bl)) fails.push(`${tn}: termo proibido -> ${bl.trim().slice(0, 60)}`)
    if (!prTemplate.includes('Desenvolvido com apoio do Claude Code.')) fails.push(`${tn}: sem a linha final "Desenvolvido com apoio do Claude Code."`)
    if (isGitlab && /\bgh pr\b|\bPR\b(?! reviewer)/.test(prTemplate)) fails.push(`${tn}: ainda fala de PR/gh num projeto GitLab (deve ser MR/glab)`)
  }

  for (const [tn, tc] of [['docs/specs/README.md', specsReadme], ['docs/adr/README.md', adrReadme]])
    if (tc !== null) for (const bl of tc.split('\n'))
      if (FORBIDDEN.test(bl) && !/exemplo:/i.test(bl)) fails.push(`${tn}: termo proibido -> ${bl.trim().slice(0, 60)}`)

  let generated = []
  try {
    generated = readdirSync(join(dir, 'docs', 'agents')).filter((f) => f.endsWith('.md'))
  } catch {
    fails.push('docs/agents/ ausente')
  }

  for (const f of generated) {
    const content = read(join('docs', 'agents', f))
    if (!content.startsWith('# ')) fails.push(`docs/agents/${f}: não começa com heading '# '`)
  }

  // toda referência docs/agents/*.md em AGENTS.md e CLAUDE.md deve resolver
  for (const [name, content] of [['AGENTS.md', agents], ['CLAUDE.md', claude]]) {
    if (content === null) continue
    for (const m of content.matchAll(/docs\/agents\/([\w-]+\.md)/g)) {
      if (!generated.includes(m[1])) fails.push(`${name}: referencia docs/agents/${m[1]} inexistente`)
    }
  }
  // todo arquivo QUE ESTA SKILL GERA deve estar no índice. Só os que o manifesto conhece:
  // outras ferramentas escrevem em docs/agents/ (ex.: setup-matt-pocock-skills põe domain.md
  // e issue-tracker.md lá), e cobrar índice de arquivo que não é nosso é falso positivo.
  if (agents !== null)
    for (const f of generated) {
      if (!(f.replace(/\.md$/, '') in docs)) continue
      if (!agents.includes(`docs/agents/${f}`)) fails.push(`AGENTS.md: docs/agents/${f} fora do índice`)
    }
  // nenhum placeholder global remanescente
  const artifacts = [
    ['AGENTS.md', agents],
    ['CLAUDE.md', claude],
    ['SETUP-CHECKLIST.md', checklist],
    ['docs/adr/0001-init.md', adr],
    ['docs/specs/README.md', specsReadme],
    ['docs/adr/README.md', adrReadme],
    [isGitlab ? '.gitlab/merge_request_templates/Default.md' : '.github/pull_request_template.md', prTemplate],
    ...generated.map((f) => [`docs/agents/${f}`, read(join('docs', 'agents', f))]),
  ]
  for (const [name, content] of artifacts) {
    if (content === null) continue
    for (const ph of ['<app-name>', '<deploy-provider>']) {
      if (content.includes(ph)) fails.push(`${name}: placeholder global ${ph} não substituído`)
    }
  }
  if (generated.includes('agent-workflow.md') && read('LESSONS.md') === null)
    fails.push('LESSONS.md ausente (agent-tooling ativo)')

  // --- coerência da forja: o que o generate escolheu tem de valer em TODO o texto não-CI ---
  // GitLab: nada de comandos/flags do gh fora do doc ops (que é GitHub Actions e leva a nota de porte).
  // GitHub: nenhum glab.
  const SOBRA_GH = /\bgh (pr|run|api|issue)\b|--body-file|--jq\b|--base\b|glab mr comment|GitHub\b/
  const scan = [] // [nome, conteúdo]
  for (const f of generated) if (f !== 'ops.md') scan.push([`docs/agents/${f}`, read(join('docs', 'agents', f))])
  const walkRead = (rel) => {
    let names = []
    try { names = readdirSync(join(dir, rel)) } catch { return }
    for (const n of names) {
      const r = join(rel, n)
      try {
        if (statSync(join(dir, r)).isDirectory()) walkRead(r)
        else if (/\.(md|json)$/.test(n)) scan.push([r, read(r)])
      } catch {}
    }
  }
  walkRead('.claude')
  scan.push(['AGENTS.md', agents])
  for (const [name, content] of scan) {
    if (content === null) continue
    if (isGitlab) {
      for (const bl of content.split('\n')) if (SOBRA_GH.test(bl)) fails.push(`${name}: sobra de GitHub num projeto GitLab -> ${bl.trim().slice(0, 70)}`)
    } else if (/\bglab\b/.test(content)) fails.push(`${name}: menciona glab num projeto GitHub`)
  }
  if (isGitlab && generated.includes('ops.md')) {
    const ops = read(join('docs', 'agents', 'ops.md'))
    if (!(ops.includes('GitHub Actions') && ops.includes('.gitlab-ci.yml'))) fails.push('docs/agents/ops.md: projeto GitLab sem a nota de que o CI gerado é GitHub Actions e precisa ser portado para .gitlab-ci.yml')
  }

  // --- payload (.claude/**): existe? e as lacunas foram fechadas? ---
  // É a checagem que faltava e que deixava a doc prometer review agents inexistentes.
  const { enabled: outEnabled } = closeToggles(Object.keys(outToggles).filter((k) => outToggles[k]))
  outEnabled.add('core')

  // agent-tooling: o checklist de setup tem de criar os rótulos de selo (comando da forja certa)
  // e marcar o revisado-por-humano como passo do responsável
  if (outEnabled.has('agent-tooling') && checklist !== null) {
    const lc = isGitlab ? 'glab label create' : 'gh label create'
    for (const l of ['revisado-por-fable', 'revisado-por-opus', 'revisado-por-sonnet', 'revisado-por-humano'])
      if (!checklist.includes(l)) fails.push(`SETUP-CHECKLIST.md: sem o rótulo ${l} (agent-tooling ativo)`)
    if (!checklist.includes(lc)) fails.push(`SETUP-CHECKLIST.md: sem o comando de criar rótulos da forja (${lc})`)
    if (!/responsável/i.test(checklist)) fails.push('SETUP-CHECKLIST.md: revisado-por-humano não está marcado como passo do responsável')
  }
  // agent-tooling: o /review-pr tem de mandar comentar as mudanças na forja (não é seção do corpo)
  if (outEnabled.has('agent-tooling')) {
    const rp = read(join('.claude', 'commands', 'review-pr.md')) || ''
    if (!/Mudanças na forja/.test(rp) || !(isGitlab ? /glab mr note/ : /gh pr comment/).test(rp))
      fails.push('.claude/commands/review-pr.md: sem o comentário final de "Mudanças na forja" no PR/MR')
  }
  // escala de gravidade é crítico/alto/médio/baixo: nada de grave/leve nem do inglês em maiúsculas
  for (const [name, content] of scan) {
    if (content === null) continue
    for (const bl of content.split('\n')) {
      if (/\bgraves?\b|\b(CRITICAL|HIGH|MEDIUM|LOW)\b/.test(bl)) fails.push(`${name}: escala de gravidade antiga -> ${bl.trim().slice(0, 70)}`)
    }
  }

  for (const [rel, meta] of Object.entries(payloadReg)) {
    if (!meta.toggles.every((t) => outEnabled.has(t))) continue
    const target = rel.replaceAll('<app-name>', outAppName)
    const content = read(join('.claude', target))
    if (content === null) {
      fails.push(`.claude/${target} ausente — a doc gerada promete este artefato (ver 'artefatos:' do módulo que o documenta)`)
      continue
    }
    // lacuna autorada não fechada: o arquivo existe mas é gabarito, que é órfão de 2º grau
    for (const m of content.matchAll(/\{\{TODO:([\w-]+)\}\}/g))
      fails.push(`.claude/${target}: lacuna {{TODO:${m[1]}}} não preenchida — o Ato 5 precisa fechá-la a partir do grill`)
    // slot computado que sobrou = bug do generate, não do agente
    for (const m of content.matchAll(/\{\{(?!TODO:)([^}]+)\}\}/g))
      fails.push(`.claude/${target}: slot '{{${m[1]}}}' não substituído pelo generate`)
  }

  if (fails.length) {
    console.error('CHECK-OUTPUT FAIL:\n' + fails.join('\n'))
    process.exit(1)
  }
  const payloadCount = Object.values(payloadReg).filter((m) => m.toggles.every((t) => outEnabled.has(t))).length
  console.log(
    `CHECK-OUTPUT OK: ${generated.length} docs + índice + CLAUDE.md + SETUP-CHECKLIST.md + ADR de INIT + ${payloadCount} artefatos .claude/`
  )
  process.exit(0)
}

// todo id de módulo deve estar em canonicalOrder
for (const id of ids) {
  if (!canonicalSet.has(id)) errors.push(`${idToFile[id]}: id '${id}' não está em manifest.canonicalOrder`)
}

// todo id em canonicalOrder deve ter arquivo correspondente
for (const id of canonicalOrder) {
  if (!ids.has(id)) errors.push(`manifest.json: canonicalOrder tem id '${id}' sem módulo correspondente`)
}

// todo id referenciado em toggles deve existir
for (const [toggle, toggleIds] of Object.entries(toggles)) {
  for (const id of toggleIds) {
    if (!ids.has(id)) errors.push(`manifest.json: toggles.${toggle} referencia id '${id}' inexistente`)
  }
}

// todo toggle (exceto core) precisa de um signal em manifest.signals — é o que ancora a
// recomendação de toggles do Ato 2 (derivar do grill em vez de perguntar cold)
const signals = manifest.signals || {}
for (const t of Object.keys(toggles)) {
  if (t !== 'core' && !(t in signals)) errors.push(`manifest.json: toggle '${t}' sem entrada em signals`)
}
for (const t of Object.keys(signals)) {
  if (!(t in toggles)) errors.push(`manifest.json: signals.${t} não é um toggle conhecido`)
}

// todo doc registrado em manifest.docs deve ter ao menos um módulo
for (const doc of Object.keys(docs)) {
  if (!Object.values(idToDoc).includes(doc)) errors.push(`manifest.json: docs.${doc} sem módulo correspondente`)
}

// todo destino de deps deve existir (chave e valores)
for (const [id, depIds] of Object.entries(deps)) {
  if (!ids.has(id)) errors.push(`manifest.json: deps tem chave '${id}' sem módulo correspondente`)
  for (const depId of depIds) {
    if (!ids.has(depId)) errors.push(`manifest.json: deps.${id} referencia id '${depId}' inexistente`)
  }
}

if (errors.length) { console.error('VALIDATE FAIL:\n' + errors.join('\n')); process.exit(1) }
console.log(`VALIDATE OK: ${files.length} módulos`)
