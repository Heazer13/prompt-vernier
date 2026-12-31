/* Fausse appli Hermès pour barre.test.mjs : champs contenteditable, conversations, service simulé,
 * et faux « @hermes/plugin-sdk ». */
import * as React from 'react'
import { createElement as h, createContext, useContext, useEffect, useLayoutEffect, useReducer, useRef, Fragment } from 'react'
import { createRoot } from 'react-dom/client'
import { atom } from 'nanostores'
import { useStore } from '@nanostores/react'

const convs = {
  A: { nom: 'Conversation A', runtime: 'rt-a', stored: 'st-a', draft: '' },
  B: { nom: 'Conversation B', runtime: 'rt-b', stored: 'st-b', draft: '' },
  N: { nom: 'Nouvelle', runtime: null, stored: null, draft: '' }
}
let panneaux = [{ cle: 'p1', conv: 'A' }]
let contribs = []
let generation = 0
let rendre = () => {}
const surfaces = new Set()
const journal = { ecritures: [], envoyes: [] }
const reglages = { tardif: false }
const focused = atom('rt-a'), profil = atom('default')
const occupees = atom({}), occupe = atom(false)
const travailler = (runtime, ms) => {
  const maj = v => { occupees.set({ ...occupees.get(), [runtime]: v }); occupe.set(!!occupees.get()[focused.get()]) }
  maj(true); if (ms) setTimeout(() => maj(false), ms)
}

/* ─── Texte du champ ─── */
function lire(el) {
  let out = ''
  const marcher = (n, dernier) => {
    if (n.nodeType === 3) out += n.data
    else if (n.nodeName === 'BR') { if (!dernier) out += '\n' }
    else {
      if (/^(DIV|P)$/.test(n.nodeName) && out && !out.endsWith('\n')) out += '\n'
      n.childNodes.forEach((c, i) => marcher(c, i === n.childNodes.length - 1))
    }
  }
  el.childNodes.forEach((c, i) => marcher(c, i === el.childNodes.length - 1))
  return out.replace(/\u00a0/g, ' ')
}
/* L'appli transforme les références en pastilles : guillemets -> accents graves, ponctuation collée perdue. */
const hydrater = t => t.replace(/@(file|folder|url|image|tool|line|terminal|session):(`[^`]*`|"[^"]*"|'[^']*'|[^\s`"']+)/g,
  (_, k, v) => '@' + k + ':`' + (/^[`"']/.test(v) ? v.slice(1, -1) : v.replace(/[,.;!?]+$/, '')) + '`')

/* ─── Adressage des champs ─── */
const repond = (s, adresse) => {
  const c = convs[s.conv]
  if (adresse === null) return c.runtime === focused.get()
  if (adresse === 'new') return !c.runtime && !c.stored && s.cle === panneaux[0].cle
  return adresse === c.runtime || adresse === c.stored
}
const surface = adresse => [...surfaces].find(s => repond(s, adresse))
const convDe = adresse => Object.values(convs).find(c => adresse === 'new' ? !c.runtime && !c.stored : adresse && (c.runtime === adresse || c.stored === adresse))
const composer = {
  async getDraft(adresse) {
    const s = surface(adresse)
    if (s && !s.el.dataset.bloque) return lire(s.el)
    return (s ? convs[s.conv] : convDe(adresse))?.draft || null
  },
  async setDraft(adresse, texte) {
    const s = surface(adresse)
    if (!s || s.el.dataset.bloque) return false
    const actif = document.activeElement
    s.el.textContent = hydrater(texte)
    convs[s.conv].draft = s.el.textContent
    journal.ecritures.push({ conv: s.conv, texte: s.el.textContent })
    const autreChamp = actif && actif !== s.el && actif.dataset?.slot === 'composer-rich-input'
    if (!document.hidden && !document.querySelector('[role=dialog]') && !autreChamp) {
      s.el.focus({ preventScroll: true })
      const r = document.createRange(); r.selectNodeContents(s.el); r.collapse(false)
      getSelection().removeAllRanges(); getSelection().addRange(r)
      s.el.scrollTop = s.el.scrollHeight
    }
    return true
  }
}

/* ─── Service simulé ─── */
const svc = {
  appels: [], travaux: new Map(), coupee: false, n: 0,
  enAttente: () => [...svc.travaux.values()].filter(t => !t.fini).length,
  finir(reponse, rang) {
    const l = [...svc.travaux.values()].filter(t => !t.fini)
    const t = l[rang ?? l.length - 1]
    if (!t) return false
    t.fini = true
    svc.n++
    t.resultat = { ok: true, moteur: 'DeepSeek', modele: 'deepseek/deepseek-v4.1-flash', reflexion: false, ms: 6200, a_verifier: [],
      prompt: `Prompt complet n°${svc.n}\n\n- Objectif : ${t.params.texte}\n- Format : court.`, ...reponse }
    t.attentes.splice(0).forEach(a => a.oui(t.resultat))
    return true
  },
  couper() { for (const t of svc.travaux.values()) t.attentes.splice(0).forEach(a => a.non(new Error('gateway disconnected'))) },
  annonce(nom, quoi) {
    const t = [...svc.travaux.values()].filter(x => !x.fini).pop()
    for (const [n, f] of evenements) if (n === 'plugin.ameliorer-brouillon.etape') f({ payload: { jeton: t.params.jeton, nom, quoi } })
  }
}
function requestProfile(route, methode, params, delai) {
  svc.appels.push({ route, methode, params: structuredClone(params), delai })
  if (svc.coupee) return Promise.reject(new Error('not connected'))
  if (methode.endsWith('.annuler')) return Promise.resolve({ ok: true })
  let t = svc.travaux.get(params.jeton)
  if (!t) svc.travaux.set(params.jeton, (t = { params, attentes: [], fini: false }))
  if (t.fini) return Promise.resolve(t.resultat)
  return new Promise((oui, non) => t.attentes.push({ oui, non }))
}

/* ─── SDK et contexte du plugin ─── */
const Session = createContext({ sessionId: null, storedSessionId: null })
window.__react = React
window.__sdk = {
  atom, useValue: useStore, useComposerSession: () => useContext(Session),
  COMPOSER_AREAS: { top: 'composer.top' }, KEYBINDS_AREA: 'keybinds', PALETTE_AREA: 'palette',
  host: { composer, state: { focusedSessionId: focused, busyBySession: occupees, busy: occupe, profile: profil }, requestProfile,
    profileRoutes: async () => [{ profile: 'default', targetProfile: 'default', connectionId: 'local', mode: 'local' }] }
}
let jeter = [], evenements = []
const ctx = {
  storage: {
    get: (k, d) => { const v = localStorage.getItem('pv:' + k); return v === null ? d : JSON.parse(v) },
    set: (k, v) => localStorage.setItem('pv:' + k, JSON.stringify(v)),
    remove: k => localStorage.removeItem('pv:' + k)
  },
  register: c => { contribs = [...contribs, c]; rendre() },
  onDispose: f => jeter.push(f),
  onEvent: (n, f) => evenements.push([n, f])
}

/* ─── Interface de la fausse appli ─── */
function Champ({ p }) {
  const ref = useRef(null)
  const effet = reglages.tardif ? useEffect : useLayoutEffect
  effet(() => {
    const el = ref.current, c = convs[p.conv]
    el.textContent = c.draft
    const s = { cle: p.cle, conv: p.conv, el }
    surfaces.add(s)
    return () => { c.draft = lire(el); surfaces.delete(s) }
  }, [p.conv])
  return h('div', {
    ref, 'data-slot': 'composer-rich-input', contentEditable: true, suppressContentEditableWarning: true, spellCheck: false,
    onFocus: () => focused.set(convs[p.conv].runtime),
    onInput: () => { convs[p.conv].draft = lire(ref.current) },
    onKeyDown: e => {
      if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
        e.preventDefault(); journal.envoyes.push(lire(ref.current)); ref.current.textContent = ''; convs[p.conv].draft = ''
        if (convs[p.conv].runtime) travailler(convs[p.conv].runtime, 4000)
      }
    }
  })
}
function Panneau({ p }) {
  const c = convs[p.conv]
  return h('section', { 'data-chat-surface': '', 'data-panel': p.cle },
    h('nav', null, Object.entries(convs).map(([k, v]) => h('button', {
      key: k, type: 'button', 'data-conv': k, 'aria-pressed': k === p.conv,
      onClick: () => { panneaux = panneaux.map(x => x.cle === p.cle ? { ...x, conv: k } : x); focused.set(v.runtime); rendre() }
    }, v.nom))),
    h('div', { className: 'msgs' }),
    h('div', { className: 'zone' },
      h(Session.Provider, { value: { sessionId: c.runtime, storedSessionId: c.stored } },
        contribs.filter(x => x.area === 'composer.top').map(x => h(Fragment, { key: generation + x.id }, x.render()))),
      h(Champ, { p })))
}
function Palette() {
  const [ouverte, basculer] = useReducer(x => !x, false)
  useEffect(() => {
    const f = e => {
      if (!(e.metaKey || e.ctrlKey)) return
      if (e.code === 'KeyK') { e.preventDefault(); basculer() }
      if (e.shiftKey && e.code === 'KeyE') { e.preventDefault(); contribs.filter(c => c.area === 'keybinds').forEach(c => c.data.run()) }
    }
    addEventListener('keydown', f)
    return () => removeEventListener('keydown', f)
  }, [])
  return ouverte && h('div', { role: 'dialog' }, contribs.filter(c => c.area === 'palette').map(c =>
    h('button', { key: c.id, type: 'button', onClick: () => { basculer(); setTimeout(() => c.data.run(), 30) } }, c.data.label)))
}
function Appli() {
  const [, maj] = useReducer(x => x + 1, 0)
  rendre = maj
  return h(Fragment, null, h('main', null, panneaux.map(p => h(Panneau, { key: p.cle, p }))), h(Palette))
}

window.__svc = svc
window.__banc = {
  convs, journal, reglages, travailler,
  profil: (nom, brouillon) => { profil.set(nom); convs.N.draft = brouillon; for (const s of surfaces) if (s.conv === 'N') s.el.textContent = brouillon },
  lire: (i = 0) => lire(document.querySelectorAll('[data-slot="composer-rich-input"]')[i]),
  monter() { createRoot(document.getElementById('app')).render(h(Appli)) },
  cote() { panneaux = [{ cle: 'p1', conv: 'A' }, { cle: 'p2', conv: 'B' }]; rendre() },
  fermer() { panneaux = []; rendre() },
  nommer(k, rt, st) { convs[k].runtime = rt; convs[k].stored = st; focused.set(rt); rendre() },
  /* mode « neuf » : le code du plugin est réévalué, comme un vrai rechargement. */
  charger(mode = 'neuf') {
    if (mode === 'neuf') { const s = document.createElement('script'); s.textContent = window.__code; document.head.appendChild(s); s.remove() }
    generation++
    window.__plugin.default.register(ctx)
  },
  decharger() { jeter.splice(0).forEach(f => f()); evenements = []; contribs = []; rendre() }
}
