#!/usr/bin/env node
// Regenera EXAMPLE-OUTPUT.md a partir dos módulos reais em sections/**.
// Rodar sempre que corpo de módulo, manifest.docs ou o formato de output mudar:
//   node gen-example.mjs
// Usa a MESMA montagem da geração real (generate.mjs) — o exemplo é o output
// do perfil fixo abaixo com o glossário/domínio não preenchido (grill pulado,
// placeholders de domínio literais), concatenado num arquivo só com banners
// delimitando cada arquivo.
import { writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { loadModules, assemble, renderFiles } from './generate.mjs'

const DIR = new URL('.', import.meta.url).pathname
const APP = 'demo-app'
const DEPLOY = 'Coolify'
const PROFILE = '{"auth":true,"rbac":true,"ci-cd":true}'

const mods = loadModules()
const { files } = assemble(PROFILE)
const rendered = renderFiles({
  files,
  mods,
  subs: { '<app-name>': APP, '<deploy-provider>': DEPLOY },
  appName: APP,
})

// AGENTS.md (índice) abre o exemplo; os docs/agents/*.md vêm em seguida
const ordered = [...rendered.filter((r) => r.path === 'AGENTS.md'), ...rendered.filter((r) => r.path !== 'AGENTS.md')]

const BANNER = '═'.repeat(12)
const parts = [
  `<!-- EXEMPLO gerado por gen-example.mjs: perfil {auth,rbac,ci-cd}, <app-name>=${APP}, <deploy-provider>=${DEPLOY}, grill/domínio não preenchido. ` +
    'Placeholders de domínio (<ROLE_A>,<entity>) permanecem literais. ' +
    'Cada bloco delimitado por um banner "arquivo:" é um arquivo separado no projeto-alvo. -->\n',
]
for (const { path, content } of ordered) parts.push(`<!-- ${BANNER} arquivo: ${path} ${BANNER} -->\n\n${content}`)

writeFileSync(join(DIR, 'EXAMPLE-OUTPUT.md'), parts.join('\n'))
console.log(`EXAMPLE-OUTPUT.md regenerado: índice + ${ordered.length - 1} arquivos docs/agents`)
