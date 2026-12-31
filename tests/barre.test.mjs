/* Banc hostile de la barre « ✨ Améliorer » : vrai plugin.js, vrai Chrome sans tête, fausse appli (barre.banc.js).
 * node barre.test.mjs [filtre]
 * MODULES=…/node_modules  CHROME=/chemin/de/chrome  PLUGIN=copie/de/plugin.js  CAPTURES=dossier */
import { createRequire } from 'node:module'
import { mkdtempSync, mkdirSync, rmSync, readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const ICI = dirname(fileURLToPath(import.meta.url))
const MODULES = process.env.MODULES || new URL('../node_modules', import.meta.url).pathname
const PLUGIN = resolve(process.env.PLUGIN || join(ICI, '../ameliorer-brouillon/desktop/plugin.js'))
const CAPTURES = process.env.CAPTURES || join(tmpdir(), 'barre-captures')
const FILTRE = process.argv[2] ? new RegExp(process.argv[2], 'i') : null
const require = createRequire(join(MODULES, 'x.js'))
const esbuild = require('esbuild')
const { chromium } = require('playwright-core')

/* ─── Regroupement ─── */
const commun = { bundle: true, write: false, format: 'iife', nodePaths: [MODULES], define: { 'process.env.NODE_ENV': '"development"' }, logLevel: 'error' }
const appli = (await esbuild.build({ ...commun, entryPoints: [join(ICI, 'barre.banc.js')] })).outputFiles[0].text
const virtuel = {
  name: 'sdk-faux',
  setup(b) {
    b.onResolve({ filter: /^(react|@hermes\/plugin-sdk)$/ }, a => ({ path: a.path, namespace: 'global' }))
    b.onLoad({ filter: /.*/, namespace: 'global' }, a => ({ contents: `module.exports = window.${a.path === 'react' ? '__react' : '__sdk'}` }))
  }
}
const plugin = (await esbuild.build({ ...commun, entryPoints: [PLUGIN], globalName: '__plugin', plugins: [virtuel] })).outputFiles[0].text + '\nwindow.__plugin = __plugin'

const THEMES = {
  clair: '--fond:#ffffff;--ui-text-primary:#1d1d1f;--ui-text-secondary:#5f6068;--ui-text-tertiary:#8a8b93;--ui-control-hover-background:#ececf0;--ui-accent:#2f6fed;--ui-stroke-secondary:#d4d4da;--ui-green:#1a8f45;--ui-red:#c62828;--ui-yellow:#9a6700',
  sombre: '--fond:#161618;--ui-text-primary:#ececee;--ui-text-secondary:#a5a6ad;--ui-text-tertiary:#73747c;--ui-control-hover-background:#2a2a2e;--ui-accent:#6ea0ff;--ui-stroke-secondary:#3a3a40;--ui-green:#4cc97a;--ui-red:#ff7b72;--ui-yellow:#e3b341'
}
const page_html = theme => `<!doctype html><meta charset="utf-8"><title>banc</title><style>
:root{${THEMES[theme]}}*{box-sizing:border-box}body{margin:0;background:var(--fond);color:var(--ui-text-primary);font:14px -apple-system,system-ui,sans-serif}
main{display:flex;gap:8px;padding:8px}section{flex:1;min-width:0}nav{display:flex;gap:4px;font-size:11px;flex-wrap:wrap}.msgs{height:30px}
.zone{border:1px solid var(--ui-stroke-secondary);border-radius:14px;padding:8px}
[data-slot=composer-rich-input]{min-height:40px;max-height:140px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;outline:none;padding:4px}
[role=dialog]{position:fixed;top:40px;left:20px;background:var(--fond);border:1px solid var(--ui-stroke-secondary);padding:12px}</style>
<div id="app"></div><input id="recherche" aria-label="recherche" placeholder="recherche">`

/* Compte les minuteries et les écouteurs encore vivants. */
const ESPION = () => {
  const T = (window.__minuteries = { intervalles: new Set(), delais: new Set(), compo: 0 })
  const si = window.setInterval.bind(window), ci = window.clearInterval.bind(window)
  const st = window.setTimeout.bind(window), ct = window.clearTimeout.bind(window)
  window.setInterval = (f, d, ...a) => { const i = si(f, d, ...a); T.intervalles.add(i); return i }
  window.clearInterval = i => { T.intervalles.delete(i); ci(i) }
  window.setTimeout = (f, d, ...a) => { const i = st(() => { T.delais.delete(i); f(...a) }, d); T.delais.add(i); return i }
  window.clearTimeout = i => { T.delais.delete(i); ct(i) }
  const ae = window.addEventListener.bind(window), re = window.removeEventListener.bind(window)
  window.addEventListener = (n, ...a) => { if (n.startsWith('composition')) T.compo++; ae(n, ...a) }
  window.removeEventListener = (n, ...a) => { if (n.startsWith('composition')) T.compo--; re(n, ...a) }
  window.__textes = new Set()
  document.addEventListener('DOMContentLoaded', () => new MutationObserver(() => {
    for (const e of document.querySelectorAll('.pv')) {
      for (const n of e.querySelectorAll('span,button,[title]')) { window.__textes.add(n.textContent); if (n.title) window.__textes.add(n.title) }
    }
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true }))
}

/* ─── Navigateur, profil neuf ─── */
const profil = mkdtempSync(join(tmpdir(), 'barre-profil-'))
const navigateur = await chromium.launchPersistentContext(profil, {
  headless: true, ...(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: 'chrome' }), viewport: { width: 700, height: 520 }
})
navigateur.setDefaultTimeout(5000)
await navigateur.addInitScript(ESPION)
let courante = 'clair'
await navigateur.route('**/*', r => r.request().url().startsWith('https://banc.local/')
  ? r.fulfill({ contentType: 'text/html', body: page_html(courante) }) : r.abort())

const consoleErreurs = []
const textesVus = new Set()
let nom = ''

async function ouvrir({ theme = 'clair', largeur = 700, tardif = false } = {}) {
  courante = theme
  const page = await navigateur.newPage()
  await page.setViewportSize({ width: largeur, height: 520 })
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) consoleErreurs.push(`[${nom}] ${m.text().slice(0, 200)}`) })
  page.on('pageerror', e => consoleErreurs.push(`[${nom}] ${e.message}`))
  await page.goto('https://banc.local/')
  await page.evaluate(() => localStorage.clear())
  await page.addScriptTag({ content: appli })
  await page.evaluate(([code, tardif]) => { window.__code = code; __banc.reglages.tardif = tardif; __banc.monter(); __banc.charger() }, [plugin, tardif])
  await page.locator('.pv').first().waitFor()
  return outils(page)
}

function outils(page) {
  const P = i => page.locator('[data-panel]').nth(i)
  const o = {
    page,
    champ: (i = 0) => P(i).locator('[data-slot=composer-rich-input]'),
    lire: (i = 0) => page.evaluate(i => __banc.lire(i), i),
    barre: (i = 0) => P(i).locator('.pv').evaluate(e => [...e.children].filter(c => c.tagName !== 'STYLE').map(c => c.textContent).join(' | ')),
    bouton: (texte, i = 0) => P(i).locator('.pv').getByRole('button', { name: texte, exact: true }),
    clic: (texte, i = 0) => o.bouton(texte, i).click({ timeout: 2500 }),
    a: async (texte, i = 0) => (await o.bouton(texte, i).count()) > 0,
    async fin(i = 0) { await o.champ(i).click(); await page.keyboard.press('Meta+ArrowDown'); await page.keyboard.press('End') },
    async dicter(texte, i = 0) {
      await o.fin(i)
      for (const [k, ligne] of texte.split('\n').entries()) { if (k) await page.keyboard.press('Shift+Enter'); if (ligne) await page.keyboard.insertText(ligne) }
    },
    async vider(i = 0) { await o.champ(i).click(); await page.keyboard.press('Meta+a'); await page.keyboard.press('Backspace') },
    conv: (k, i = 0) => P(i).locator(`[data-conv=${k}]`).click(),
    attente: (n = 1) => page.waitForFunction(n => __svc.enAttente() >= n, n),
    async lancer(i = 0) { await o.clic('✨ Améliorer', i); await o.attente() },
    async finir(reponse, rang) { await page.evaluate(([r, k]) => __svc.finir(r ?? {}, k), [reponse, rang]); await page.waitForTimeout(150) },
    appels: (m = 'ameliorer') => page.evaluate(m => __svc.appels.filter(a => a.methode.endsWith('.' + m)).map(a => a.params), m),
    ecritures: () => page.evaluate(() => __banc.journal.ecritures),
    tic: () => page.waitForTimeout(1250),
    async close() { for (const t of await page.evaluate(() => [...window.__textes])) textesVus.add(t); await page.close() }
  }
  return o
}

/* ─── Sortie ─── */
const bilan = []
let fautes = []
const verifie = (libelle, ok, detail = '') => {
  console.log(`  ${ok ? 'ok' : 'KO'}  ${libelle}${!ok && detail !== '' ? '  → ' + JSON.stringify(detail).slice(0, 260) : ''}`)
  if (!ok) fautes.push(libelle)
}
const egal = (libelle, obtenu, voulu) => verifie(libelle, obtenu === voulu, { obtenu, voulu })
async function scenario(titre, f, options) {
  if (FILTRE && !FILTRE.test(titre)) return
  nom = titre; fautes = []
  console.log('\n' + titre)
  let o
  try { o = await ouvrir(options); await f(o) } catch (e) { verifie('le scénario va au bout : ' + e.message.split('\n').slice(0, 3).join(' '), false) }
  await o?.close().catch(() => {})
  bilan.push([titre, fautes.length === 0, fautes])
}

const ANGLES = [{ quoi: 'objection', texte: 'Rappelle d’abord depuis quand il fait froid, avant toute demande.' }, { quoi: 'piege', texte: 'Demande un jour de passage précis plutôt qu’une réponse.' }]
const D = 'fais moi un mail pour le proprio, la chaudière est en panne depuis lundi'
const prompt = n => `Prompt complet n°${n}\n\n- Objectif : ${D}\n- Format : court.`
async function ameliore(o, texte = D, i = 0) { await o.dicter(texte, i); await o.lancer(i); await o.finir() }

/* ═══ Les 20 scénarios demandés ═══ */
await scenario('01 clic, Original, Version améliorée', async o => {
  await ameliore(o)
  egal('le texte est remplacé', await o.lire(), prompt(1))
  await o.clic('Original'); egal('Original rend la dictée mot pour mot', await o.lire(), D)
  await o.clic('Version améliorée'); egal('Version améliorée remet le prompt', await o.lire(), prompt(1))
})

await scenario('01e idée courte, mission et retour exact sans envoi', async o => {
  const court = 'Comment progresser aux échecs ?'
  const mission = 'Tu es entraîneur d’échecs. Mon objectif est de progresser. Aide-moi à distinguer un oubli de menace d’une erreur de calcul et à tester le progrès sur une autre position.'
  await o.dicter(court); await o.lancer(); await o.finir({expert: true, prompt: mission, reflexion: true})
  egal('mission dans le champ', await o.lire(), mission)
  verifie('rôle annoncé', (await o.barre()).includes('Mission d’expert'),await o.barre())
  await o.clic('Original'); egal('aucune perte', await o.lire(),court)
  await o.clic('Version améliorée'); egal('même version', await o.lire(), mission)
  egal('un seul appel', (await o.appels()).length, 1)
})

await scenario('01b liste complète, six absences et Original sans promesse de raccourci', async o => {
  const texte = 'il faut 12 tables, 45 chaises, 8 nappes, 300 verres et 17 lampes pour Karim'
  await o.dicter(texte); await o.lancer(); await o.finir({ a_verifier: ['12', '45', '8', '300', '17', 'Karim'] })
  egal('retour par le bouton', await o.bouton('Original').getAttribute('title'), 'Retrouve ta dictée mot pour mot')
  const resume = o.page.locator('.pv-verifier summary')
  egal('compte avant dépliage', await resume.innerText(), 'À vérifier : 6 éléments absents')
  const brouillon = await o.lire(); await resume.click()
  egal('tout est lisible', await o.page.locator('.pv-verifier div').innerText(), '« 12 », « 45 », « 8 », « 300 », « 17 », « Karim »')
  egal('pas de débordement', await o.page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0)
  egal('pas de réécriture au dépliage', await o.lire(), brouillon)
  egal('pas de nouvel appel', (await o.appels()).length, 1)
  mkdirSync(CAPTURES, { recursive: true })
  await o.page.locator('.zone').screenshot({ path: join(CAPTURES, 'six-absences.png') })
  await o.clic('Original'); egal('Original restitue les six éléments', await o.lire(), texte)
  egal('avertissement retiré', await o.page.locator('.pv-verifier').count(), 0)
}, { largeur: 320 })

await scenario('02 fenêtre sans focus et onglet masqué', async o => {
  await o.dicter(D); await o.lancer()
  const autre = await navigateur.newPage(); await autre.bringToFront()
  await o.page.evaluate(() => {
    Object.defineProperty(document, 'hidden', { configurable: true, get: () => true })
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' })
    document.activeElement.blur(); document.dispatchEvent(new Event('visibilitychange')); dispatchEvent(new Event('blur'))
  })
  await o.finir()
  egal('le prompt est posé quand même', await o.lire(), prompt(1))
  verifie('aucun focus volé', await o.page.evaluate(() => document.activeElement === document.body))
  await autre.close()
})

await scenario('03 elle continue à dicter pendant l’attente', async o => {
  await o.dicter(D); await o.lancer()
  await o.dicter(' et ajoute que j’ai un bébé'); await o.finir()
  egal('prompt + la suite', await o.lire(), prompt(1) + '\n\net ajoute que j’ai un bébé')
  await o.clic('Original'); egal('Original garde tous les mots', (await o.lire()).replace(/\s+/g, ' '), D + ' et ajoute que j’ai un bébé')
})

await scenario('04 elle réécrit tout pendant l’attente', async o => {
  await o.dicter(D); await o.lancer()
  await o.vider(); await o.dicter('non en fait appelle le syndic'); await o.finir()
  egal('rien d’écrasé', await o.lire(), 'non en fait appelle le syndic')
  verifie('message + « Mettre le prompt »', await o.a('Mettre le prompt'), await o.barre())
  await o.clic('Mettre le prompt'); egal('le prompt est posé', await o.lire(), prompt(1))
  await o.clic('Original'); egal('son texte est sous « Original »', await o.lire(), 'non en fait appelle le syndic')
})

await scenario('05 changement de conversation pendant l’attente', async o => {
  await o.conv('B'); await o.dicter('brouillon de B'); await o.conv('A')
  await o.dicter(D); await o.lancer(); await o.conv('B'); await o.finir()
  egal('rien dans la mauvaise conversation', await o.lire(), 'brouillon de B')
  egal('la barre de B est neutre', await o.barre(), '✨ Améliorer')
  await o.tic(); await o.conv('A'); await o.page.waitForTimeout(250)
  egal('le prompt se pose au retour', await o.lire(), prompt(1))
  await o.conv('B'); egal('B toujours intact', await o.lire(), 'brouillon de B')
})

await scenario('06 message envoyé pendant l’attente', async o => {
  await o.dicter(D); await o.lancer(); await o.champ().press('Enter'); await o.finir(); await o.tic()
  egal('rien ne revient', await o.lire(), '')
  egal('la barre repart à zéro', await o.barre(), '✨ Améliorer')
})

await scenario('07 Annuler', async o => {
  await o.dicter(D); await o.lancer(); await o.clic('Annuler'); await o.page.waitForTimeout(100)
  egal('annulation envoyée au service', (await o.appels('annuler')).length, 1)
  await o.finir(); egal('le texte n’a pas bougé', await o.lire(), D)
  egal('barre neutre', await o.barre(), '✨ Améliorer')
})

await scenario('08 Refaire deux fois', async o => {
  await ameliore(o)
  await o.clic('✨ Refaire'); await o.attente(); await o.finir()
  await o.clic('✨ Refaire'); await o.attente(); await o.finir()
  const a = await o.appels()
  egal('le service repart de la première dictée', a[2].texte, D)
  egal('« precedente » transmis', a[2].precedente, prompt(2))
  egal('3e version dans le champ', await o.lire(), prompt(3))
  await o.clic('Original'); egal('Original = toute première dictée', await o.lire(), D)
})

await scenario('09 Refaire après retouche à la main', async o => {
  await ameliore(o); await o.dicter(' Signé Léo.'); await o.tic()
  verifie('le bouton redevient « Améliorer »', await o.a('✨ Améliorer'), await o.barre())
  await o.lancer(); const a = await o.appels()
  egal('le texte retouché part au service', a[1].texte, prompt(1) + ' Signé Léo.')
  await o.finir(); await o.clic('Original'); egal('la retouche est récupérable', await o.lire(), prompt(1) + ' Signé Léo.')
})

await scenario('10 erreur du service puis Réessayer', async o => {
  await o.dicter(D); await o.lancer(); await o.finir({ ok: false, message: 'Command Code ne répond pas pour le moment.' })
  verifie('erreur dite, texte annoncé intact', /Command Code ne répond pas.*Ton texte n’a pas bougé/.test(await o.barre()), await o.barre())
  egal('texte intact', await o.lire(), D)
  await o.clic('✨ Réessayer'); await o.attente(); await o.finir()
  verifie('Réessayer aboutit', (await o.lire()).startsWith('Prompt complet'), await o.lire())
  await o.clic('Original'); egal('Original = dictée', await o.lire(), D)
})

await scenario('11 liaison coupée une fois', async o => {
  await o.dicter(D); await o.lancer(); await o.page.evaluate(() => __svc.couper())
  await o.page.waitForTimeout(1800); const a = await o.appels()
  egal('deux appels', a.length, 2); egal('même jeton', a[1].jeton, a[0].jeton)
  await o.finir(); egal('le prompt arrive', await o.lire(), prompt(1))
})

for (const mode of ['neuf', 'meme']) {
  await scenario(`12 plugin rechargé en plein travail (${mode === 'neuf' ? 'code neuf' : 'même module'})`, async o => {
    await o.dicter(D); await o.lancer()
    await o.page.evaluate(mode => { __banc.decharger(); __banc.charger(mode) }, mode)
    await o.page.waitForTimeout(150); await o.finir(); await o.page.waitForTimeout(300)
    egal('un seul dépôt', (await o.ecritures()).length, 1)
    egal('contenu juste', await o.lire(), prompt(1))
    egal('un seul travail côté service', new Set((await o.appels()).map(a => a.jeton)).size, 1)
    await o.clic('Original'); egal('Original = dictée', await o.lire(), D)
  })
}

await scenario('13 nouvelle conversation qui reçoit un identifiant', async o => {
  await o.conv('N'); await o.dicter(D); await o.lancer()
  await o.page.evaluate(() => __banc.nommer('N', 'rt-n', 'st-n')); await o.page.waitForTimeout(200)
  verifie('la barre suit toujours le travail', /réfléchit|écrit/.test(await o.barre()), await o.barre())
  await o.finir(); await o.tic()
  egal('le prompt arrive dans cette conversation', await o.lire(), prompt(1))
  verifie('« Original » disponible', await o.a('Original'), await o.barre())
})

await scenario('14 deux conversations côte à côte', async o => {
  await o.page.evaluate(() => __banc.cote()); await o.champ(1).waitFor()
  await o.dicter('texte de gauche', 0); await o.dicter('texte de droite', 1)
  await o.lancer(1); await o.finir()
  egal('gauche intacte', await o.lire(0), 'texte de gauche')
  verifie('droite améliorée', (await o.lire(1)).includes('Objectif : texte de droite'), await o.lire(1))
  await o.clic('Original', 1); egal('Original à droite', await o.lire(1), 'texte de droite')
  await o.lancer(0); await o.clic('✨ Améliorer', 1); await o.attente(2)
  await o.finir({ prompt: 'POUR GAUCHE' }, 0); await o.finir({ prompt: 'POUR DROITE' }, 0)
  egal('chacun son résultat (G)', await o.lire(0), 'POUR GAUCHE'); egal('chacun son résultat (D)', await o.lire(1), 'POUR DROITE')
}, { largeur: 900 })

await scenario('15 champ vide au clic', async o => {
  await o.clic('✨ Améliorer'); await o.page.waitForTimeout(150)
  verifie('phrase d’aide', (await o.barre()).includes('Dicte ou écris ta demande'), await o.barre())
  egal('aucun appel au service', (await o.appels()).length, 0)
  await o.dicter('salut'); await o.tic(); verifie('l’aide disparaît dès qu’elle écrit', !(await o.barre()).includes('Dicte'), await o.barre())
})

await scenario('16 raccourci et palette', async o => {
  await o.dicter(D); await o.page.keyboard.press('Meta+Shift+E'); await o.attente(); await o.finir()
  egal('raccourci', await o.lire(), prompt(1))
  await o.clic('Original'); await o.page.keyboard.press('Meta+k')
  await o.page.getByRole('button', { name: '✨ Améliorer mon prompt' }).click(); await o.attente(); await o.finir()
  egal('palette', await o.lire(), prompt(2))
  await o.page.evaluate(() => __banc.cote()); await o.champ(1).waitFor(); await o.dicter('celui de droite', 1)
  await o.page.keyboard.press('Meta+Shift+E'); await o.attente(); await o.finir()
  verifie('côte à côte : le raccourci vise le champ où elle écrit', (await o.lire(1)).includes('Objectif : celui de droite'), await o.lire(1))
}, { largeur: 900 })

await scenario('17a 12 000 caractères', async o => {
  const long = Array.from({ length: 200 }, (_, i) => `Point ${i} : il faut vérifier la ligne du budget et le dire.`).join('\n').slice(0, 12000)
  await o.dicter('x'); await o.vider(); await o.champ().click(); await o.page.keyboard.insertText(long)
  const lu = await o.lire(); await o.lancer(); await o.finir(); await o.page.waitForTimeout(150)
  egal('tout part au service', (await o.appels())[0].texte.length, lu.length)
  egal('le prompt se relit depuis le début', await o.champ().evaluate(e => e.scrollTop), 0)
  await o.clic('Original'); egal('Original intact (12 000)', await o.lire(), lu)
})
await scenario('17b emojis, retours à la ligne, @file:', async o => {
  const t = 'Salut 👨‍👩‍👧 🇫🇷 !\n\n  • regarde @file:src/a.ts.\n1) puis dis-moi 🙏🏽'
  await o.dicter(t); const lu = await o.lire(); await o.lancer(); await o.finir()
  await o.clic('Original')
  egal('Original mot pour mot (hors accents graves de la pastille)', (await o.lire()).replace('`src/a.ts`', 'src/a.ts'), lu)
})

await scenario('18a dix clics de suite au même endroit', async o => {
  await o.dicter(D); const b = await o.bouton('✨ Améliorer').boundingBox()
  for (let i = 0; i < 10; i++) await o.page.mouse.click(b.x + b.width / 2, b.y + b.height / 2)
  await o.page.waitForTimeout(150)
  egal('un seul travail', new Set((await o.appels()).map(a => a.jeton)).size, 1)
  egal('pas annulé par mégarde', (await o.appels('annuler')).length, 0)
})
await scenario('18b double-clic sur Améliorer', async o => {
  await o.dicter(D); await o.bouton('✨ Améliorer').dblclick(); await o.page.waitForTimeout(150)
  egal('un travail, zéro annulation', [(await o.appels()).length, (await o.appels('annuler')).length].join('/'), '1/0')
})
await scenario('18c double-clic sur Refaire', async o => {
  await ameliore(o); await o.bouton('✨ Refaire').dblclick(); await o.page.waitForTimeout(200)
  egal('pas annulé par le 2e clic', (await o.appels('annuler')).length, 0)
  verifie('un travail est en cours', /réfléchit/.test(await o.barre()), await o.barre())
})
await scenario('18d double-clic sur Original', async o => {
  await ameliore(o); await o.bouton('Original').dblclick(); await o.page.waitForTimeout(150)
  egal('reste sur la dictée', await o.lire(), D)
})

await scenario('20 320 / 480 / 900 px, clair et sombre', async first => {
  mkdirSync(CAPTURES, { recursive: true })
  const images = []
  const etats = {
    neuf: async o => { await o.dicter(D) },
    travail: async o => { await o.dicter(D); await o.lancer(); await o.page.evaluate(() => __svc.annonce('DeepSeek', 'ecrit')) },
    fait: async o => { await o.dicter(D); await o.lancer(); await o.finir({ reflexion: true, ms: 14800 }) },
    angles: async o => { await o.dicter(D); await o.lancer(); await o.finir({ reflexion: true, angles: ANGLES, a_verifier: ['14 septembre'], revenus: ['samedi'], ajoutes: ['45'] }) },
    reprise: async o => { await o.dicter(D); await o.lancer(); await o.page.evaluate(() => __svc.annonce('DeepSeek', 'reprend')) },
    verifier: async o => { await o.dicter(D); await o.lancer(); await o.finir({ a_verifier: ['https://exemple.fr/dossiers/locataires/2026/chaudiere-en-panne-reclamation-numero-4589213', '14 septembre'] }) },
    original: async o => { await o.dicter(D); await o.lancer(); await o.finir(); await o.clic('Original') },
    conflit: async o => { await o.dicter(D); await o.lancer(); await o.vider(); await o.dicter('autre chose'); await o.finir() },
    erreur: async o => { await o.dicter(D); await o.lancer(); await o.finir({ ok: false, message: 'Ton forfait Command Code est épuisé pour le moment (retour dans 2 h).' }) },
    vide: async o => { await o.clic('✨ Améliorer') }
  }
  for (const theme of ['clair', 'sombre']) for (const largeur of [320, 480, 900]) {
    const debords = []
    for (const [etat, faire] of Object.entries(etats)) {
      const o = await ouvrir({ theme, largeur }); await faire(o); await o.page.waitForTimeout(120)
      const d = await o.page.evaluate(() => {
        const b = document.querySelector('.pv').getBoundingClientRect()
        const dehors = [...document.querySelectorAll('.pv > :not(style)')].filter(e => { const r = e.getBoundingClientRect(); return r.right > b.right + 1 || e.scrollWidth > e.clientWidth + 1 && e.clientWidth }).map(e => e.textContent.slice(0, 40))
        return { dehors, page: document.documentElement.scrollWidth - innerWidth, h: Math.round(b.height) }
      })
      if (d.dehors.length || d.page > 0) debords.push({ etat, ...d })
      images.push({ theme, largeur, etat, h: d.h, src: (await o.page.locator('.zone').screenshot()).toString('base64') })
      await o.close()
    }
    verifie(`${theme} ${largeur} px : aucun débordement`, debords.length === 0, debords)
  }
  for (const theme of ['clair', 'sombre']) {
    const planche = await navigateur.newPage(); await planche.setViewportSize({ width: 1760, height: 900 })
    await planche.setContent(`<body style="margin:0;padding:10px;background:${theme === 'clair' ? '#bbb' : '#444'};font:12px system-ui;display:grid;grid-template-columns:320px 480px 900px;gap:8px;align-items:start">` +
      Object.keys(etats).flatMap(e => [320, 480, 900].map(l => { const i = images.find(x => x.theme === theme && x.largeur === l && x.etat === e); return `<figure style="margin:0"><figcaption>${e} · ${l} · barre ${i.h}px</figcaption><img style="max-width:100%;display:block" src="data:image/png;base64,${i.src}"></figure>` })).join(''))
    await planche.screenshot({ path: join(CAPTURES, `planche-${theme}.png`), fullPage: true }); await planche.close()
  }
  console.log('  captures : ' + CAPTURES)
})

/* ═══ Angles morts : déjà dans le texte, un seul bouton ═══ */
await scenario('M1 mémoire visible, réversible, sans envoi', async o => {
  const texte = 'Explique le séchage de la poterie.\n\nRepères mémoire : lecture sur papier.'
  await o.dicter(D); await o.lancer(); await o.finir({ memoire: 1, prompt: texte })
  egal('repère visible', await o.lire(), texte)
  egal('indicateur', await o.barre(), '🧠 Mémoire · DeepSeek | Original | ✨ Refaire')
  await o.clic('Original'); egal('sans repère', await o.lire(), D)
  await o.clic('Version améliorée'); egal('repère rétabli', await o.lire(), texte)
  egal('aucun envoi', await o.page.evaluate(() => __banc.journal.envoyes.length), 0)
  egal('un seul appel', await o.page.evaluate(() => __svc.appels.length), 1)
})

await scenario('A1 un clic, un appel, aucun choix : les angles sont déjà dans le texte', async o => {
  egal('au repos, un seul bouton', await o.barre(), '✨ Améliorer')
  await o.dicter(D); egal('rien ne part avant le clic', (await o.page.evaluate(() => __svc.appels.length)), 0)
  await o.lancer(); await o.finir({ angles: ANGLES, reflexion: true, prompt: 'Écris au proprio. ' + ANGLES[0].texte })
  egal('texte posé tel que rendu', await o.lire(), 'Écris au proprio. ' + ANGLES[0].texte)
  egal('barre', await o.barre(), 'Amélioré par DeepSeek · 2 angles morts traités | Original | ✨ Refaire')
  const titre = await o.page.locator('.pv-fait').getAttribute('title')
  verifie('le détail est au survol', ANGLES.every(a => titre.includes(a.texte)) && titre.includes('réflexion élevée') && titre.includes('Command Code'), titre)
  egal('aucun bouton « Angle mort »', await o.page.locator('.pv button', { hasText: /angle/i }).count(), 0)
  egal('un seul appel', await o.page.evaluate(() => __svc.appels.map(a => a.methode).join()), 'plugin.ameliorer-brouillon.ameliorer')
  egal('rien d’envoyé dans la conversation', await o.page.evaluate(() => __banc.journal.envoyes.length), 0)
  await o.clic('Original'); egal('Original mot pour mot', await o.lire(), D)
  await o.clic('Version améliorée'); egal('retour exact', await o.lire(), 'Écris au proprio. ' + ANGLES[0].texte)
}, { largeur: 320 })
await scenario('A2 singulier, aucun angle, réflexion non attestée', async o => {
  await o.dicter(D); await o.lancer(); await o.finir({ angles: ANGLES.slice(0, 1) })
  verifie('singulier', (await o.barre()).startsWith('Amélioré par DeepSeek · 1 angle mort traité |'), await o.barre())
  verifie('réflexion pas affirmée', !(await o.page.locator('.pv-fait').getAttribute('title')).includes('réflexion'))
  await o.clic('✨ Refaire'); await o.attente(); await o.finir({ angles: [] })
  egal('sans angle, rien n’est prétendu', await o.barre(), 'Amélioré par DeepSeek | Original | ✨ Refaire')
})
await scenario('A3 texte déjà prêt : champ jamais réécrit', async o => {
  await o.dicter(D); await o.lancer(); await o.finir({ intact: true, prompt: D, angles: [] })
  egal('même texte', await o.lire(), D); egal('aucune écriture', (await o.ecritures()).length, 0)
  egal('dit simplement', await o.barre(), 'Déjà clair, gardé tel quel | ✨ Refaire')
})
await scenario('A4 les trois doutes se lisent, puis partent avec une retouche', async o => {
  await o.dicter(D); await o.lancer(); await o.finir({ a_verifier: ['14 septembre'], revenus: ['samedi'], ajoutes: ['45', 'installe'] })
  const b = await o.barre()
  verifie('perdu', b.includes('À vérifier : « 14 septembre » n’y est plus'), b)
  verifie('corrigé mais revenu', b.includes('Tu l’avais corrigé : « samedi »'), b)
  verifie('ajouté', b.includes('Pas dans ta dictée : « 45 », « installe »'), b)
  await o.dicter(' Merci.'); await o.tic()
  egal('plus d’alerte sur un texte retouché', await o.page.locator('.pv-verifier').count(), 0)
})
await scenario('A5 chaque refus du contrôle garde la dictée', async o => {
  await o.dicter(D)
  for (const message of ['La réécriture ne changeait presque rien, elle n’a pas été gardée.', 'Ton forfait Command Code est épuisé pour le moment (retour dans 2 h).']) {
    await (await o.a('✨ Réessayer') ? o.clic('✨ Réessayer') : o.clic('✨ Améliorer')); await o.attente(); await o.finir({ ok: false, message })
    verifie('dit quoi', (await o.barre()).includes(message) && (await o.barre()).includes('Ton texte n’a pas bougé.'), await o.barre())
    egal('dictée intacte', await o.lire(), D)
  }
  egal('aucune écriture', (await o.ecritures()).length, 0)
  await o.clic('Fermer'); egal('retour au repos', await o.barre(), '✨ Améliorer')
})
await scenario('A6 {{variables}} : allées et retours exacts', async o => {
  const t = 'Bonjour {{prenom}}, commande {{ commande.numero }} et {{{signature}}}'
  await o.dicter(t); await o.lancer(); await o.finir({ prompt: 'Écris à {{prenom}} pour {{ commande.numero }}. {{{signature}}}' })
  egal('posées telles quelles', await o.lire(), 'Écris à {{prenom}} pour {{ commande.numero }}. {{{signature}}}')
  await o.clic('Original'); egal('rendues telles quelles', await o.lire(), t)
})
for (const [version, ligne] of Object.entries({
  5: { phase: 'fait', original: D, source: D, prompt: 'Ancien prompt', pose: 'Ancien prompt', moteur: 'DeepSeek' },
  8: { phase: 'fait', original: D, source: D, prompt: D, pose: D, direct: true, angle: 'Une idée', cherche: null, surDemande: true }
})) {
  await scenario(`A7 mise à jour depuis la version ${version} avec un essai encore ouvert`, async o => {
    const champ = ligne.pose
    await o.page.evaluate(([l, champ]) => {
      __banc.decharger(); localStorage.setItem('pv:lignes', JSON.stringify([{ jeton: 'ancien-jeton', cible: 'rt-a', fil: 'st-a', t: Date.now(), ...l }]))
      const z = document.querySelector('[data-slot="composer-rich-input"]'); z.textContent = champ; __banc.convs.A.draft = champ; __banc.charger()
    }, [ligne, champ])
    await o.tic()
    if (version === '5') { await o.clic('Original'); egal('la dictée d’avant la mise à jour revient', await o.lire(), D) }
    else egal('l’ancienne recherche disparaît', await o.barre(), '✨ Améliorer')
    egal('aucun appel', await o.page.evaluate(() => __svc.appels.length), 0)
  })
}

/* ═══ Attaques en plus ═══ */
await scenario('H1 Annuler pendant « Refaire » : la dictée reste récupérable', async o => {
  await ameliore(o); await o.clic('✨ Refaire'); await o.attente(); await o.clic('Annuler'); await o.tic()
  verifie('« Original » toujours là', await o.a('Original'), await o.barre())
  if (await o.a('Original')) { await o.clic('Original'); egal('dictée rendue', await o.lire(), D) }
})
await scenario('H2 erreur pendant « Refaire » puis Réessayer', async o => {
  await ameliore(o); await o.clic('✨ Refaire'); await o.attente(); await o.finir({ ok: false, message: 'Pas de connexion à Internet.' })
  await o.clic('✨ Réessayer'); await o.attente(); await o.finir(); await o.clic('Original')
  egal('Original = la dictée, pas l’ancien prompt', await o.lire(), D)
})
await scenario('H2b erreur pendant « Refaire » puis Fermer', async o => {
  await ameliore(o); await o.clic('✨ Refaire'); await o.attente(); await o.finir({ ok: false, message: 'Pas de connexion à Internet.' })
  await o.clic('Fermer'); await o.tic(); verifie('« Original » toujours là', await o.a('Original'), await o.barre())
})
await scenario('H3 champ vidé par mégarde après amélioration (⌘A, Suppr, ou ⌘Z de l’appli)', async o => {
  await ameliore(o); await o.vider(); await o.tic()
  const b = await o.barre()
  const rendre = (await o.a('Reprendre ma dictée')) ? 'Reprendre ma dictée' : (await o.a('Original')) ? 'Original' : null
  verifie('un bouton permet encore de retrouver la dictée', !!rendre, b)
  if (rendre) { await o.clic(rendre); egal('dictée rendue', await o.lire(), D) }
})
await scenario('H4 champ bloqué un instant quand le résultat arrive', async o => {
  await o.dicter(D); await o.lancer()
  await o.champ().evaluate(e => (e.dataset.bloque = '1')); await o.finir()
  await o.champ().evaluate(e => delete e.dataset.bloque); await o.tic(); await o.tic()
  verifie('pas de barre coincée : prompt posé ou bouton', (await o.lire()) === prompt(1) || (await o.a('Mettre le prompt')), await o.barre())
})
await scenario('H5 dictée macOS / accent en cours quand le résultat arrive', async o => {
  await o.dicter(D); await o.lancer(); await o.fin()
  const cdp = await navigateur.newCDPSession(o.page)
  const compose = t => cdp.send('Input.imeSetComposition', { text: t, selectionStart: t.length, selectionEnd: t.length })
  await compose(' et dis'); await o.finir(); await o.page.waitForTimeout(300)
  const pendant = await o.barre()
  verifie('pas de faux « tu as changé le texte » pendant la saisie', !pendant.includes('tu as changé'), pendant)
  await compose(' et dis que c’est urgent'); await cdp.send('Input.insertText', { text: ' et dis que c’est urgent' })
  await o.tic(); await o.tic()
  const champ = await o.lire()
  const orig = (await o.a('Original')) ? (await o.clic('Original'), await o.lire()) : ''
  verifie('les mots dictés sont tous gardés', champ.includes('que c’est urgent') || orig.includes('que c’est urgent'), { champ, orig })
})
await scenario('H6 raccourci appuyé deux fois (impatience, touche répétée)', async o => {
  await o.dicter(D); await o.page.keyboard.press('Meta+Shift+E'); await o.attente()
  await o.page.keyboard.press('Meta+Shift+E'); await o.page.waitForTimeout(150)
  egal('le 2e appui n’annule pas', (await o.appels('annuler')).length, 0)
})
await scenario('H7 liaison coupée 8 secondes', async o => {
  await o.dicter(D); await o.lancer(); await o.page.evaluate(() => { __svc.coupee = true; __svc.couper() })
  await o.page.waitForTimeout(8000); await o.page.evaluate(() => (__svc.coupee = false))
  await o.page.waitForTimeout(1800); await o.finir(); await o.tic()
  egal('le travail en cours est rejoint', await o.lire(), prompt(1))
})
await scenario('H9 elle tape ailleurs (recherche) quand le résultat arrive', async o => {
  await o.dicter(D); await o.lancer(); await o.page.click('#recherche'); await o.page.keyboard.type('chaud'); await o.finir()
  await o.page.keyboard.type('iere')
  egal('la saisie reste dans la recherche', await o.page.inputValue('#recherche'), 'chaudiere')
  egal('le prompt est posé', await o.lire(), prompt(1))
})
await scenario('H10 appli relancée après amélioration', async o => {
  await ameliore(o)
  await o.page.reload(); await o.page.addScriptTag({ content: appli })
  await o.page.evaluate(([code, t]) => { window.__code = code; __banc.convs.A.draft = t; __banc.monter(); __banc.charger() }, [plugin, prompt(1)])
  await o.tic(); await o.clic('Original'); egal('Original survit au redémarrage', await o.lire(), D)
})
await scenario('H11 message envoyé après amélioration, puis nouveau message', async o => {
  await ameliore(o); await o.champ().press('Enter'); await o.tic()
  verifie('plus de « ✓ Amélioré » sur un champ vide', !/Amélioré|Refaire/.test(await o.barre()), await o.barre())
  await o.dicter('un tout autre message'); await o.tic()
  egal('le nouveau message reste', await o.lire(), 'un tout autre message')
  verifie('aucun « ✓ Amélioré » ni « Original » sur le nouveau message', !/Amélioré|Original/.test(await o.barre()), await o.barre())
})
await scenario('H12 nouvelle conversation quittée pour une ancienne (ne pas la suivre)', async o => {
  await o.dicter('brouillon de A'); await o.conv('N'); await o.dicter(D); await o.lancer(); await o.conv('A'); await o.finir(); await o.tic()
  egal('A intacte', await o.lire(), 'brouillon de A'); egal('barre de A neutre', await o.barre(), '✨ Améliorer')
  await o.conv('N'); await o.page.waitForTimeout(250); egal('le prompt attend dans la nouvelle', await o.lire(), prompt(1))
})
await scenario('H8 [SUPPOSÉ] brouillon restauré par l’appli après les effets de la barre', async o => {
  await o.dicter(D); await o.lancer(); await o.conv('B'); await o.finir(); await o.conv('A'); await o.page.waitForTimeout(300); await o.tic()
  egal('le prompt n’est pas perdu au retour', await o.lire(), prompt(1))
}, { tardif: true })

await scenario('19 aucun « 30 », compte à rebours, ni autre moteur', async o => {
  await o.dicter(D); await o.lancer(); await o.page.waitForTimeout(2200)
  const t1 = await o.barre(); await o.page.waitForTimeout(1200)
  egal('rien ne défile pendant l’attente', await o.barre(), t1)
  await o.finir(); for (const t of await o.page.evaluate(() => [...window.__textes])) textesVus.add(t)
  const tout = [...textesVus].filter(t => !t.startsWith('.pv') && !t.includes('Prompt complet'))
  verifie('pas de « 30 »', !tout.some(t => /\b30\b/.test(t)), tout.filter(t => /\b30\b/.test(t)))
  verifie('pas de compte à rebours', !tout.some(t => /rebours|restant|encore \d|dans \d+ ?s\b/i.test(t)), tout.filter(t => /rebours|restant/i.test(t)))
  const autres = tout.filter(t => /ChatGPT|Claude|Gemini|Kimi/i.test(t))
  verifie('aucun autre moteur n’est nommé', autres.length === 0, autres)
})

await scenario('SDK1 annulation native : le bouton ne mange pas la frappe', async o => {
  await ameliore(o)
  const libre = await o.champ().evaluate(el => el.dispatchEvent(new InputEvent('beforeinput', {
    bubbles: true, cancelable: true, inputType: 'historyUndo'
  })))
  verifie('l’hôte garde son annulation native', libre)
  await o.page.waitForTimeout(200)
  egal('aucune nouvelle écriture imposée', await o.lire(), prompt(1))
  await o.clic('Original'); egal('la commande dédiée reste disponible', await o.lire(), D)
})

await scenario('SDK2 autre volet : ne pas déplacer son défilement', async o => {
  await o.page.evaluate(() => __banc.cote()); await o.champ(1).waitFor()
  await o.dicter('demande pour la gauche', 0); await o.lancer(0)
  await o.champ(1).click(); const long = 'lecture dans l’autre volet\n'.repeat(90).trim()
  await o.page.keyboard.insertText(long); await o.page.waitForTimeout(170)
  const lu = await o.lire(1)
  const depart = await o.champ(1).evaluate(e => { e.scrollTop = 90; return e.scrollTop })
  verifie('le second volet est bien défilé', depart > 0)
  await o.finir(); await o.page.waitForTimeout(150)
  egal('même défilement à droite', await o.champ(1).evaluate(e => e.scrollTop), depart)
  egal('le texte de droite n’a pas changé', await o.lire(1), lu)
  verifie('le bon champ a reçu la réponse', (await o.lire(0)).includes('demande pour la gauche'))
}, { largeur: 900 })

/* ═══ Longues attentes : chaque scénario échoue sur la 1.1.1 ═══ */
const recharger = async (o, brouillon) => {
  await o.page.reload(); await o.page.addScriptTag({ content: appli })
  await o.page.evaluate(([code, t]) => { window.__code = code; __banc.convs.A.draft = t; __banc.monter(); __banc.charger() }, [plugin, brouillon])
  await o.page.locator('.pv').first().waitFor()
}
await scenario('L1 raccourci sur un champ vidé alors qu’un prompt attend', async o => {
  await o.dicter(D); await o.lancer(); await o.vider(); await o.finir(); await o.tic()
  verifie('le prompt est proposé', await o.a('Mettre le prompt'), await o.barre())
  await o.page.keyboard.press('Meta+Shift+E'); await o.page.waitForTimeout(150)
  verifie('prompt et dictée restent proposés', await o.a('Mettre le prompt') && await o.a('Reprendre ma dictée'), await o.barre())
  await o.clic('Reprendre ma dictée'); egal('dictée rendue', await o.lire(), D)
})
await scenario('L2 raccourci avec un prompt en attente, puis Annuler', async o => {
  await o.dicter(D); await o.lancer(); await o.vider(); await o.dicter('autre demande'); await o.finir()
  await o.page.keyboard.press('Meta+Shift+E'); await o.attente(); await o.clic('Annuler'); await o.page.waitForTimeout(100)
  egal('son texte n’a pas bougé', await o.lire(), 'autre demande')
  verifie('le premier prompt est toujours là', await o.a('Mettre le prompt'), await o.barre())
})
await scenario('L3 champ vidé par mégarde pendant que l’assistant travaille déjà', async o => {
  await o.page.evaluate(() => __banc.travailler('rt-a')); await o.dicter(D); await o.lancer(); await o.vider(); await o.finir(); await o.tic()
  verifie('la dictée reste récupérable (pendant l’attente)', await o.a('Reprendre ma dictée'), await o.barre())
  await o.clic('Mettre le prompt'); await o.tic(); await o.vider(); await o.tic()
  verifie('la dictée reste récupérable (après)', await o.a('Reprendre ma dictée'), await o.barre())
  await o.clic('Reprendre ma dictée'); egal('dictée rendue', await o.lire(), D)
})
await scenario('L4 message envoyé pendant l’attente, réponse finie avant le prompt', async o => {
  await o.dicter(D); await o.lancer(); await o.champ().press('Enter'); await o.tic()
  await o.dicter('la demande suivante')
  verifie('la barre est libre pour le message suivant', await o.a('✨ Améliorer'), await o.barre())
  egal('travail inutile arrêté', (await o.appels('annuler')).length, 1)
  await o.page.evaluate(() => __svc.finir({}, 0)); await o.tic()
  egal('le message suivant est intact', await o.lire(), 'la demande suivante')
})
await scenario('L5 conversation neuve d’un autre profil', async o => {
  await o.conv('N'); await o.dicter(D); await o.lancer()
  await o.page.evaluate(d => __banc.profil('travail', d), D); await o.page.waitForTimeout(100)
  egal('barre neutre dans l’autre profil', await o.barre(), '✨ Améliorer')
  await o.finir(); await o.tic(); egal('même texte, autre profil : champ intact', await o.lire(), D)
  await o.page.evaluate(d => __banc.profil('default', d), D); await o.tic()
  egal('le prompt se pose au retour dans son profil', await o.lire(), prompt(1))
})
await scenario('L6 mot ou nombre prolongé pendant l’attente', async o => {
  await o.dicter('un budget de 100'); await o.lancer(); await o.dicter('0 euros'); await o.finir()
  egal('ni prompt périmé ni « 0 » orphelin', await o.lire(), 'un budget de 1000 euros')
  verifie('le choix reste offert', await o.a('Mettre le prompt'), await o.barre())
})
await scenario('L7 suite dictée : Original au caractère près', async o => {
  await o.dicter(D); await o.lancer(); await o.dicter(', et vite'); await o.finir()
  await o.clic('Original'); egal('ponctuation et espaces compris', await o.lire(), D + ', et vite')
})
await scenario('L8 retouche illisible un instant au clic sur « Original »', async o => {
  await ameliore(o); await o.dicter(' Signé Léo.')
  await o.page.evaluate(() => { const c = __sdk.host.composer, g = c.getDraft; let n = 1; c.getDraft = a => (n-- > 0 ? Promise.resolve(null) : g(a)) })
  await o.clic('Original'); await o.page.waitForTimeout(500); egal('dictée rendue', await o.lire(), D)
  await o.clic('Version améliorée'); egal('la retouche n’est pas perdue', await o.lire(), prompt(1) + ' Signé Léo.')
})
await scenario('L9 « Refaire » en cours, application rouverte bien plus tard', async o => {
  await ameliore(o); await o.clic('✨ Refaire'); await o.attente()
  await o.page.evaluate(() => { const l = JSON.parse(localStorage.getItem('pv:lignes')); l[0].t -= 600000; localStorage.setItem('pv:lignes', JSON.stringify(l)) })
  await recharger(o, prompt(1)); await o.tic()
  verifie('« Original » toujours là', await o.a('Original'), await o.barre())
  await o.clic('Original'); egal('dictée rendue', await o.lire(), D)
})
await scenario('L10 longue coupure puis Réessayer : même travail rejoint', async o => {
  await o.page.evaluate(() => { const st = window.setTimeout; window.setTimeout = (f, d, ...a) => st(f, d === 1500 ? 5 : d, ...a) })
  await o.dicter(D); await o.lancer(); await o.page.evaluate(() => { __svc.coupee = true; __svc.couper() })
  await o.bouton('✨ Réessayer').waitFor()
  await o.page.evaluate(() => { __svc.coupee = false }); await o.finir()
  await o.clic('✨ Réessayer'); await o.page.waitForTimeout(150)
  egal('un seul travail côté service', new Set((await o.appels()).map(a => a.jeton)).size, 1)
  egal('le résultat arrive', await o.lire(), prompt(1))
})
await scenario('L11 deux fenêtres : chacune garde son « Original » après relance', async o => {
  await ameliore(o)
  await o.page.evaluate(() => { __banc.decharger(); localStorage.setItem('pv:lignes', '[]'); __banc.charger() })
  const p2 = await navigateur.newPage(); await p2.goto('https://banc.local/'); await p2.addScriptTag({ content: appli })
  await p2.evaluate(code => { window.__code = code; __banc.monter(); __banc.charger() }, plugin)
  await p2.locator('.pv').first().waitFor()
  const b = outils(p2); await b.conv('B')
  await o.vider(); await ameliore(o, 'dictée de la première fenêtre')
  const pose = await o.lire(); await ameliore(b, 'dictée de la seconde fenêtre'); await b.close()
  await recharger(o, pose); await o.tic()
  verifie('« Original » de la première', await o.a('Original'), await o.barre())
  await o.clic('Original'); egal('dictée rendue', await o.lire(), 'dictée de la première fenêtre')
})
await scenario('ZC raccourci ambigu pendant une transition entre deux volets', async o => {
  await o.dicter('premier brouillon')
  await o.page.evaluate(() => __banc.cote()); await o.champ(1).waitFor()
  await o.dicter('deuxième brouillon', 1)
  await o.page.evaluate(() => __sdk.host.state.focusedSessionId.set('transitoire'))
  await o.page.keyboard.press('Meta+Shift+E'); await o.page.waitForTimeout(300)
  egal('aucun envoi vers le service', (await o.appels()).length, 0)
  egal('champ gauche intact', await o.lire(), 'premier brouillon')
  egal('champ droit intact', await o.lire(1), 'deuxième brouillon')
}, { largeur: 900 })

await scenario('L12 double raccourci avant la lecture du champ', async o => {
  await o.dicter(D)
  await o.page.evaluate(() => { const c = __sdk.host.composer, g = c.getDraft; c.getDraft = async a => { await new Promise(r => setTimeout(r, 60)); return g(a) } })
  await o.page.keyboard.press('Meta+Shift+E'); await o.page.keyboard.press('Meta+Shift+E'); await o.page.waitForTimeout(400)
  egal('un seul travail', new Set((await o.appels()).map(a => a.jeton)).size, 1)
})
await scenario('L13 vidé après être revenu dans la conversation', async o => {
  await o.dicter(D); await o.lancer(); await o.conv('B'); await o.conv('A'); await o.tic()
  await o.vider(); await o.finir(); await o.tic()
  verifie('la dictée reste récupérable', await o.a('Reprendre ma dictée'), await o.barre())
})

/* ═══ Route : le brouillon ne quitte pas le profil local prévu ═══ */
const route = (profile, connectionId, mode) => ({ profile, targetProfile: profile, connectionId, ...(mode && { mode }) })
const router = (o, routes) => o.page.evaluate(r => { __sdk.host.profileRoutes = async () => { window.__lectures = (window.__lectures || 0) + 1; return r } }, routes)
for (const [cas, routes, voulu] of [
  ['locale seule', [route('default', 'local', 'local')], 'local'],
  ['locale après une distante du même nom', [route('default', 'serveur', 'remote'), route('default', 'local', 'local')], 'local'],
  ['locale sous un autre identifiant', [route('default', 'serveur', 'remote'), route('default', 'ce-mac', 'local')], 'ce-mac'],
  ['hôte sans champ mode', [route('default', 'serveur'), route('default', 'local')], 'local']
]) await scenario(`R1 route acceptée : ${cas}`, async o => {
  await router(o, routes); await o.dicter(D); await o.lancer(); await o.finir()
  egal('bonne connexion', await o.page.evaluate(() => __svc.appels[0].route.connectionId), voulu)
  egal('le prompt arrive', await o.lire(), prompt(1))
})
for (const [cas, routes] of [
  ['aucune', []],
  ['autre profil local', [route('travail', 'local', 'local')]],
  ['distante seule', [route('default', 'serveur', 'remote')]],
  ['distante nommée « local »', [route('default', 'local', 'remote')]]
]) await scenario(`R2 route refusée : ${cas}`, async o => {
  await router(o, routes); await o.dicter(D); await o.clic('✨ Améliorer'); await o.page.waitForTimeout(1800)
  egal('rien n’est envoyé', await o.page.evaluate(() => __svc.appels.length), 0)
  egal('une seule tentative', await o.page.evaluate(() => window.__lectures), 1)
  verifie('erreur utile', (await o.barre()).includes('Profil local « default » introuvable'), await o.barre())
  egal('texte intact', await o.lire(), D)
  await router(o, [route('default', 'local', 'local')]); await o.clic('✨ Réessayer'); await o.attente(); await o.finir()
  egal('Réessayer aboutit une fois la route revenue', await o.lire(), prompt(1))
}, { largeur: 320 })

await scenario('Z démontage : minuteries et écouteurs', async o => {
  await ameliore(o); await o.page.evaluate(() => __banc.cote()); await o.champ(1).waitFor(); await ameliore(o, 'deux', 1)
  await o.dicter('trois', 0); await o.tic(); await o.clic('✨ Améliorer', 0); await o.attente()
  await o.page.evaluate(() => { __svc.couper(); __banc.decharger(); __banc.fermer() }); await o.page.waitForTimeout(2500)
  const m = await o.page.evaluate(() => ({ intervalles: __minuteries.intervalles.size, delais: __minuteries.delais.size, compo: __minuteries.compo }))
  egal('aucune minuterie ni écouteur restant', JSON.stringify(m), '{"intervalles":0,"delais":0,"compo":0}')
}, { largeur: 900 })

await navigateur.close()
rmSync(profil, { recursive: true, force: true })

console.log('\n── Bilan ──')
if (!FILTRE) bilan.push(['console : zéro erreur ni avertissement', consoleErreurs.length === 0, consoleErreurs.slice(0, 8)])
if (consoleErreurs.length) console.log(consoleErreurs.slice(0, 8).join('\n'))
for (const [t, ok] of bilan) console.log(`${ok ? 'ok' : 'KO'}  ${t}`)
const rates = bilan.filter(b => !b[1]).length
console.log(`\n${bilan.length - rates} réussis, ${rates} ratés · plugin ${createHash('sha256').update(readFileSync(PLUGIN)).digest('hex').slice(0, 12)} · ${PLUGIN}`)
process.exit(rates ? 1 : 0)
