/* Visual demo on the test bench · Démonstration visuelle sur le banc.
 *
 *   node demo/capture.mjs            writes demo/captures/*.png (and demo.gif when ffmpeg is there)
 *
 * The real desktop/plugin.js runs in headless Chrome, inside the fake app of tests/barre.banc.js.
 * The text comes from demo/demo.py: real plugin code, model reply written by hand. It is NOT a
 * screenshot of Hermes Desktop and says nothing about the model. No key, every request is blocked.
 * Needs the same development packages as tests/barre.test.mjs. MODULES, CHROME, PYTHON and
 * CAPTURES point elsewhere.
 */
import { spawnSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const ROOT = join(HERE, '..')
const MODULES = resolve(process.env.MODULES || join(ROOT, 'node_modules'))
const OUT = resolve(process.env.CAPTURES || join(HERE, 'captures'))
const require = createRequire(join(MODULES, 'x.js'))
const esbuild = require('esbuild')
const { chromium } = require('playwright-core')

const python = spawnSync(process.env.PYTHON || 'python3', ['-B', join(HERE, 'demo.py'), '--json'], { encoding: 'utf8' })
if (python.status !== 0) throw new Error('demo.py failed:\n' + python.stderr)
const { draft, result } = JSON.parse(python.stdout)

const common = { bundle: true, write: false, format: 'iife', nodePaths: [MODULES], define: { 'process.env.NODE_ENV': '"development"' }, logLevel: 'error' }
const app = (await esbuild.build({ ...common, entryPoints: [join(ROOT, 'tests/barre.banc.js')] })).outputFiles[0].text
const fakeSdk = {
  name: 'fake-sdk',
  setup(b) {
    b.onResolve({ filter: /^(react|@hermes\/plugin-sdk)$/ }, a => ({ path: a.path, namespace: 'global' }))
    b.onLoad({ filter: /.*/, namespace: 'global' }, a => ({ contents: `module.exports = window.${a.path === 'react' ? '__react' : '__sdk'}` }))
  }
}
const plugin = (await esbuild.build({ ...common, entryPoints: [join(ROOT, 'ameliorer-brouillon/desktop/plugin.js')], globalName: '__plugin', plugins: [fakeSdk] })).outputFiles[0].text + '\nwindow.__plugin = __plugin'

const HTML = `<!doctype html><meta charset="utf-8"><title>bench</title><style>
:root{--fond:#161618;--ui-text-primary:#ececee;--ui-text-secondary:#a5a6ad;--ui-control-hover-background:#2a2a2e;--ui-accent:#6ea0ff;--ui-stroke-secondary:#3a3a40;--ui-green:#4cc97a;--ui-red:#ff7b72;--ui-yellow:#e3b341}
*{box-sizing:border-box}body{margin:0;background:var(--fond);color:var(--ui-text-primary);font:15px -apple-system,system-ui,sans-serif}
header{margin:12px 12px 0;padding:8px 12px;border:1px dashed var(--ui-yellow);border-radius:8px;color:var(--ui-yellow);font-size:12px;line-height:1.5}
main{padding:12px}nav,.msgs{display:none}.zone{border:1px solid var(--ui-stroke-secondary);border-radius:14px;padding:10px}
[data-slot=composer-rich-input]{min-height:96px;white-space:pre-wrap;overflow-wrap:anywhere;outline:none;padding:8px 4px 2px;line-height:1.5}
#recherche{display:none}</style>
<header>BANC D’ESSAI · vrai plugin.js, fausse appli, réponse du modèle écrite à la main. Exemple fictif.<br>
TEST BENCH · real plugin.js, fake app, hand-written model reply. Made-up example.</header>
<div id="app"></div><input id="recherche" aria-label="recherche">`

const profile = mkdtempSync(join(tmpdir(), 'vernier-capture-'))
const browser = await chromium.launchPersistentContext(profile, {
  headless: true, ...(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' }),
  viewport: { width: 760, height: 240 }, deviceScaleFactor: 2, reducedMotion: 'reduce'
})
try {
  await browser.route('**/*', r => r.request().url() === 'https://bench.local/' ? r.fulfill({ contentType: 'text/html', body: HTML }) : r.abort())
  const page = await browser.newPage()
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  await page.goto('https://bench.local/')
  await page.addScriptTag({ content: app })
  await page.evaluate(code => { window.__code = code; __banc.monter(); __banc.charger() }, plugin)
  await page.locator('.pv').first().waitFor()
  mkdirSync(OUT, { recursive: true })
  const field = page.locator('[data-slot=composer-rich-input]')
  const read = () => page.evaluate(() => __banc.lire(0))
  const shot = name => page.screenshot({ path: join(OUT, name) })
  const click = name => page.getByRole('button', { name, exact: true }).click()
  const expect = async (wanted, label) => {
    await page.waitForFunction(wanted => __banc.lire(0) === wanted, wanted, { timeout: 5000 }).catch(() => {})
    if (await read() !== wanted) throw new Error(`${label}: unexpected composer text`)
  }

  await field.click()
  await page.keyboard.insertText(draft)
  await shot('1-draft.png')
  await click('✨ Améliorer')
  await page.waitForFunction(() => __svc.enAttente() >= 1)
  await shot('2-working.png')
  await page.evaluate(r => __svc.finir(r), result)
  await expect(result.prompt, 'rewrite')
  await shot('3-rewritten.png')
  await click('Original')
  await expect(draft, 'Original')
  await shot('4-original.png')
  const sent = await page.evaluate(() => __banc.journal.envoyes.length)
  if (sent) throw new Error('something was sent')
  if (errors.length) throw new Error(errors.join('\n'))
} finally {
  await browser.close()
  rmSync(profile, { recursive: true, force: true })
}

const gif = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '0.5', '-pattern_type', 'glob', '-i', join(OUT, '[1-4]-*.png'),
  '-vf', 'scale=760:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse', '-loop', '0', join(OUT, 'demo.gif')], { encoding: 'utf8' })
console.log(`4 screenshots in ${OUT}` + (gif.status === 0 ? ', plus demo.gif' : ' (no GIF: ffmpeg not available)'))
console.log('Checked: rewrite placed, Original restored the draft word for word, nothing sent.')
