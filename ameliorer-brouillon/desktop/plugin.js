/**
 * ✨ Améliorer · Prompt Vernier 1.3.0
 *
 * Un clic : la dictée du champ est réécrite à sa place, angles morts traités dans le même texte.
 * « Original » la rend mot pour mot, « Refaire » repart d'elle. Un seul bouton, aucun choix à faire.
 * Un clic déclenche le modèle. Puis le brouillon est suivi par le SDK. Seule la personne envoie.
 *
 * Trois règles : ne jamais perdre un mot, ne jamais s'arrêter parce qu'elle fait autre chose
 * (changer de fenêtre, de conversation, continuer à dicter), ne jamais afficher de compte à rebours.
 *
 * Le geste « un clic réécrit, un autre rend l'original » vient d'Enhance Prompt (tuancookiez-hub, MIT) ;
 * garder le brouillon si la réécriture échoue ou s'il a changé entre-temps, de Master Prompt Mod (ydarwish1, MIT).
 */
import { createElement as h, useEffect, useRef } from 'react'
import { atom, COMPOSER_AREAS, host, KEYBINDS_AREA, PALETTE_AREA, useComposerSession, useValue } from '@hermes/plugin-sdk'

const ID = 'ameliorer-brouillon'
const PROFIL = 'default'          // le profil où la moitié Python est installée
const LIAISON = 180000            // garde-fou de la liaison, jamais affiché
const RETENUS = 6                 // conversations dont on garde l'original après un rechargement

const STYLE = `
.pv{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;min-width:0;min-height:26px;font-size:.75rem;line-height:1.35;color:var(--ui-text-secondary);-webkit-app-region:no-drag}
.pv button{font:inherit;color:var(--ui-text-primary);background:transparent;border:1px solid var(--ui-stroke-secondary);border-radius:7px;min-height:24px;padding:0 9px;cursor:pointer;white-space:nowrap;transition:background .12s,border-color .12s}
.pv button:hover{background:var(--ui-control-hover-background);border-color:var(--ui-stroke-primary,var(--ui-stroke-secondary))}
.pv button:active{background:var(--ui-control-active-background,var(--ui-control-hover-background))}
.pv button:focus-visible{outline:2px solid var(--ui-accent);outline-offset:1px}
.pv button.pv-doux{color:var(--ui-text-secondary);border-color:transparent}
.pv button.pv-doux:hover{color:var(--ui-text-primary);border-color:var(--ui-stroke-secondary)}
.pv-mot,.pv-verifier{min-width:0;overflow-wrap:anywhere}
.pv-fait{color:var(--ui-text-primary)}
.pv-fait::before{content:"✓";color:var(--ui-green,var(--ui-accent));margin-right:5px}
.pv-erreur{color:var(--ui-red)}
.pv-verifier{color:var(--ui-yellow,var(--ui-text-primary));max-width:100%;max-height:6em;overflow:auto;overscroll-behavior:contain}
.pv-verifier>summary{cursor:pointer}
.pv-verifier:focus-visible,.pv-verifier>summary:focus-visible{outline:2px solid var(--ui-accent);outline-offset:-2px}
.pv-travail{padding-left:9px;font-weight:500;color:transparent;background:linear-gradient(90deg,var(--ui-text-primary) 38%,var(--ui-accent) 50%,var(--ui-text-primary) 62%) 0 0/250% 100%;background-clip:text;-webkit-background-clip:text;animation:pv-reflet 1.6s linear infinite}
.pv-etoile{display:inline-block;animation:pv-pouls 1.2s ease-in-out infinite}
@keyframes pv-reflet{from{background-position:125% 0}to{background-position:-25% 0}}
@keyframes pv-pouls{50%{transform:scale(.72) rotate(18deg);opacity:.65}}
@media (prefers-reduced-motion:reduce){.pv-travail,.pv-etoile{animation:none}.pv-travail{color:inherit;background:none}}
`

/* ─── État : une ligne par conversation ─────────────────────────────────── */
// { jeton, cible, fil, phase, source, original, prompt, pose, avant, … }
// phase : travail · pret (attend son accord ou son retour) · fait · original · erreur · info
// source : le champ au moment du clic · pose : ce que le bouton y a écrit en dernier
// avant : la ligne à retrouver si « Refaire » est annulé ou échoue · vide : elle a vidé le champ

const $lignes = atom([])
const montes = new Set()          // champs affichés en ce moment : { cible, fil }
const vus = new Map()             // jeton → l'assistant travaillait-il déjà quand le champ a été vu rempli ?
let vivant = false
let memoriser = () => {}

const trouver = jeton => $lignes.get().find(l => l.jeton === jeton)
/** « new » désigne la conversation neuve de n'importe quel profil : la ligne ne vaut que dans le sien. */
const ailleurs = l => l.cible === 'new' && !!l.profil && l.profil !== host.state.profile.get()
const appartient = (l, m) =>
  (!!m.cible && l.cible === m.cible) || (!!m.fil && l.fil === m.fil) || (!m.cible && !m.fil && l.cible === 'new' && !ailleurs(l))

function ecrireLignes(lignes) {
  $lignes.set(lignes)
  memoriser(lignes)
}
function modifier(jeton, champs) {
  if (trouver(jeton)) ecrireLignes($lignes.get().map(l => (l.jeton === jeton ? { ...l, ...champs } : l)))
}
const oublier = jeton => ecrireLignes($lignes.get().filter(l => l.jeton !== jeton))
/** Annuler, Fermer : la version d'avant « Refaire » revient, avec son « Original ». */
const retirer = jeton => ecrireLignes($lignes.get().flatMap(l => (l.jeton !== jeton ? [l] : l.avant ? [l.avant] : [])))

/** L'adresse du champ de cette ligne : celle du champ affiché, sinon celle du clic. */
function adresse(ligne) {
  const m = [...montes].find(x => appartient(ligne, x))
  return m ? (m.cible ?? m.fil ?? 'new') : ligne.cible
}
const occupee = cible =>
  !!host.state.busyBySession.get()?.[cible] || (cible === host.state.focusedSessionId.get() && !!host.state.busy.get())
/** L'assistant s'est mis au travail et le champ est vide : message envoyé. S'il travaillait déjà, rien ne le prouve. */
const envoye = (jeton, cible) => occupee(cible) && !vus.get(jeton)
/** Le texte continue sans espace (« 100 » → « 1000 ») : la dictée a changé, ce n'est pas une suite. */
const motChange = (debut, reste) =>
  /[\p{L}\p{N}]$/u.test(debut) && /^(?:[\p{Ll}\p{N}]|[.,]\p{N}|[’'-]\p{L})/u.test(reste)

/* ─── Champ de saisie ───────────────────────────────────────────────────── */

/** Hermès avale la ponctuation collée à une référence : « @file:a.ts. » → « @file:`a.ts`. » la sauve. */
const proteger = t =>
  t.replace(/@(file|folder|url|image|tool|line|terminal|session):([^\s`"']+?)([,.;!?]+)(?=\s|$)/g, '@$1:`$2`$3')

let compose = false               // accent ou dictée macOS en cours : ne pas écrire sous le curseur
const pause = ms => new Promise(r => setTimeout(r, ms))

async function poserTexte(ligne, texte) {
  const cible = adresse(ligne)
  const avant = document.activeElement
  if (!(await host.composer.setDraft(cible, proteger(texte)))) return null
  // L’hôte accepte la pose. On ne cherche jamais l’éditeur dans le balisage de l’application.
  const apres = document.activeElement
  if (avant && avant !== apres && avant !== document.body && avant.isConnected &&
      (avant.isContentEditable || avant instanceof HTMLInputElement || avant instanceof HTMLTextAreaElement)) {
    avant.focus({ preventScroll: true })
  }
  // Confort visuel facultatif, uniquement sur le contrôle resté au premier plan.
  // Le texte et la position du curseur sont du ressort du SDK, jamais lus dans le DOM.
  const auPremierPlan = () => (host.state.focusedSessionId.get() ?? 'new') === cible &&
    !document.hidden && document.activeElement === apres && apres?.isContentEditable && apres.isConnected
  if (auPremierPlan()) requestAnimationFrame(() => {
    if (vivant && auPremierPlan()) apres.scrollTop = 0
  })
  return (await host.composer.getDraft(cible)) ?? texte
}

/* ─── Service ───────────────────────────────────────────────────────────── */

const SANS_ROUTE = 'Profil local « default » introuvable : rouvre la connexion locale d’Hermès, puis réessaie.'
/** Le SDK marque chaque route « local » ou « remote » ; un hôte sans ce champ nomme sa connexion « local ». */
const locale = r => r?.profile === PROFIL && (r.mode ? r.mode === 'local' : r.connectionId === 'local')

/** Un brouillon ne part que vers le profil local prévu, jamais vers une autre machine ni un autre profil. */
async function appeler(methode, params) {
  const route = (await host.profileRoutes())?.find(locale)
  if (!route) throw new Error(SANS_ROUTE)
  return host.requestProfile(route, `plugin.${ID}.${methode}`, params, LIAISON, { spawnPriority: 'foreground' })
}

/** Attend une réponse du service. Le même jeton rejoint le même travail : une liaison coupée ne perd rien. */
async function attendre(methode, params, encore) {
  for (let i = 0; i < 20 && vivant && encore(); i++) {
    try {
      const r = await appeler(methode, params)
      if (r) return r
    } catch (e) {
      if (e?.message === SANS_ROUTE) return { coupe: true, message: SANS_ROUTE }   // insister n'y changerait rien
      if (/unknown method|-32601/i.test(e?.message)) return { message: 'Le moteur du bouton n’est pas chargé : relance Hermès.' }
      await pause(1500)
    }
  }
  return null
}

/* ─── Gestes ────────────────────────────────────────────────────────────── */

async function ameliorer(m) {
  const cible = m.cible ?? m.fil ?? 'new'
  const texte = (await host.composer.getDraft(cible)) ?? ''
  const ancienne = $lignes.get().find(l => appartient(l, m))      // lue après l'attente : un seul travail par champ
  if (ancienne?.phase === 'travail') return
  // Raccourci sur un champ vidé alors qu'un prompt attend : le proposer, avec la dictée, au lieu de l'effacer.
  if (ancienne?.phase === 'pret' && !texte.trim()) return modifier(ancienne.jeton, { attente: false, vide: true })
  // Même prompt encore dans le champ : elle en veut un autre. Texte retouché : c'est une nouvelle demande.
  const reessai = ancienne?.phase === 'erreur' && texte === ancienne.source
  const refaire = reessai || (ancienne?.phase === 'fait' && texte === ancienne.pose)
  const ligne = {
    // Liaison perdue : « Réessayer » rejoint le travail déjà lancé au lieu d'en payer un second.
    jeton: reessai && ancienne.coupe ? ancienne.jeton : crypto.randomUUID(), cible, fil: m.fil, profil: host.state.profile.get(), t: Date.now(),
    phase: texte.trim() ? 'travail' : 'info', source: texte, original: refaire ? ancienne.original : texte,
    precedente: reessai ? ancienne.precedente : refaire ? texte : '',
    avant: ancienne?.phase === 'pret' ? { ...ancienne, attente: false }
      : ['fait', 'original'].includes(ancienne?.phase) ? { ...ancienne, avant: undefined } : ancienne?.avant
  }
  vus.set(ligne.jeton, occupee(cible))
  ecrireLignes([ligne, ...$lignes.get().filter(l => !appartient(l, m))])
  if (ligne.phase === 'travail') await suivre(ligne.jeton)
}

async function suivre(jeton) {
  const l = trouver(jeton)
  if (!l) return
  const r = await attendre('ameliorer', { jeton, texte: l.original, precedente: l.precedente, fil: l.fil, profil: l.profil },
    () => trouver(jeton)?.phase === 'travail')
  if (!vivant || trouver(jeton)?.phase !== 'travail') return
  if (!r?.ok) return modifier(jeton, { phase: 'erreur', coupe: !r || !!r.coupe, message: r?.message || 'Hermès n’a pas répondu.' })
  modifier(jeton, { phase: 'pret', attente: false, prompt: r.prompt, moteur: r.moteur, modele: r.modele, reflexion: r.reflexion, ms: r.ms,
    verifier: r.a_verifier, revenus: r.revenus, ajoutes: r.ajoutes, angles: r.angles, memoire: r.memoire || 0, precision: !!r.precision, expert: !!r.expert, intact: !!r.intact })
  await deposer(jeton)
}

/** Met le prompt dans le champ sans jamais écraser ce qu'elle a écrit entre-temps. */
async function deposer(jeton, force = false) {
  const l = trouver(jeton)
  if (l?.phase !== 'pret' || !vivant) return
  if (ailleurs(l) || (compose && !force)) return modifier(jeton, { attente: true })
  const cible = adresse(l)
  const champ = await host.composer.getDraft(cible)
  if (trouver(jeton)?.phase !== 'pret' || !vivant) return         // tranché pendant la lecture
  if (champ === null) return modifier(jeton, { attente: true })   // contenu inconnu : ne rien écrire à l'aveugle
  if (champ === '' && !force) {
    if (envoye(jeton, cible)) return oublier(jeton)                     // message déjà parti
    if (l.attente !== 1) return modifier(jeton, { attente: 1 })   // le champ se remplit peut-être encore
    return vus.has(jeton) ? modifier(jeton, { attente: false, vide: true }) : oublier(jeton)
  }
  const debut = l.source.trimEnd()
  const intact = !!champ && champ.startsWith(debut) && !motChange(debut, champ.slice(debut.length))
  if (!intact && !force) return modifier(jeton, { attente: false, vide: false })
  const suite = intact ? champ.slice(debut.length).trim() : ''    // elle a continué à dicter
  const pose = l.intact && intact ? champ   // déjà prêt : le champ n'est même pas réécrit
    : await poserTexte(l, suite ? l.prompt + '\n\n' + suite : l.prompt)
  if (pose === null) return modifier(jeton, { attente: true })    // conversation pas affichée : on pose à son retour
  modifier(jeton, {
    phase: 'fait', attente: false, vide: false, modifie: false, pose,
    original: champ && !intact ? champ : !suite ? l.original : l.original === l.source ? champ : l.original.trimEnd() + '\n\n' + suite
  })
}

let bascule = false
/** Original ⇄ version améliorée. Ce que le champ contenait est toujours gardé de l'autre côté. */
async function basculer(jeton) {
  const l = trouver(jeton)
  if (!l || bascule) return
  bascule = true
  try {
    let champ = null
    const versOriginal = l.vide || l.phase === 'fait'
    let pose = null
    for (let i = 0; pose === null && i < 8; i++) {
      if (i) await pause(200)
      champ = await host.composer.getDraft(adresse(l))            // relu à chaque essai : elle a pu écrire
      if (champ !== null) pose = await poserTexte(l, versOriginal ? l.original : l.prompt)
    }
    if (pose === null) return
    if (versOriginal && !l.prompt) return oublier(jeton)
    modifier(jeton, versOriginal
      ? { phase: 'original', pose, prompt: champ || l.prompt, modifie: false, vide: false }
      : { phase: 'fait', pose, original: champ || l.original, modifie: false, vide: false })
  } finally {
    bascule = false
  }
}

function annuler(jeton) {
  retirer(jeton)
  appeler('annuler', { jeton }).catch(() => {})
}

/** Suit le champ : retouché, vidé par mégarde (on garde la dictée) ou envoyé (la ligne s'efface). */
async function surveiller(jeton) {
  const l = trouver(jeton)
  if (!l || bascule || ailleurs(l)) return
  if (l.attente) return deposer(jeton)
  const cible = adresse(l)
  const champ = await host.composer.getDraft(cible)
  if (champ === null || trouver(jeton) !== l) return
  const vide = !champ.trim()
  if (l.phase === 'travail') {
    if (!vide) vus.set(jeton, occupee(cible))
    else if (vus.has(jeton) && envoye(jeton, cible)) {            // parti sans attendre : la barre se libère
      oublier(jeton)
      appeler('annuler', { jeton }).catch(() => {})
    }
    return
  }
  if (l.phase === 'info') return vide ? undefined : retirer(jeton)
  if (vide ? envoye(jeton, cible) || !vus.has(jeton) : l.vide && champ !== l.pose) return oublier(jeton)
  if (!vide) vus.set(jeton, occupee(cible))
  const modifie = !vide && l.pose !== undefined && champ !== l.pose
  if (vide !== !!l.vide || modifie !== !!l.modifie) modifier(jeton, { vide, modifie })
}

/** La conversation neuve vient de recevoir son identifiant : la ligne la suit si c'est bien son texte. */
async function adopter(m) {
  const l = $lignes.get().find(x => x.cible === 'new' && !ailleurs(x))
  const champ = l && (await host.composer.getDraft(m.cible ?? m.fil))
  if (champ?.startsWith((l.pose ?? l.source).trimEnd())) modifier(l.jeton, { cible: m.cible ?? m.fil, fil: m.fil })
}

// L’annulation au clavier reste native. Après un effacement, surveiller() propose
// la récupération explicite. Aucun écouteur global ne peut annuler une frappe.
function saisie() {
  const actif = host.state.focusedSessionId.get() ?? 'new'
  const l = $lignes.get().find(x => x.phase !== 'travail' && adresse(x) === actif)
  if (l) surveiller(l.jeton)
}

/** Le raccourci ne vise jamais le premier volet par défaut pendant un changement de focus. */
function depuisLeClavier() {
  const actif = host.state.focusedSessionId.get() ?? null
  const candidats = [...montes].filter(m => actif === null ? !m.cible && !m.fil : m.cible === actif)
  if (candidats.length === 1) ameliorer(candidats[0])
}

/* ─── Interface ─────────────────────────────────────────────────────────── */

const bouton = (texte, action, titre, doux) =>
  h('button', {
    key: texte, type: 'button', className: doux ? 'pv-doux' : undefined, title: titre,
    onMouseDown: e => e.preventDefault(),                         // le curseur reste dans le champ
    onClick: e => { if (e.detail < 2) action() }                  // le 2e clic d'un double-clic ne défait rien
  }, texte)
const mot = (texte, classe = '', titre) => h('span', { key: classe || 'mot', className: 'pv-mot ' + classe, title: titre }, texte)
const abrege = t => (t.length > 34 ? t.slice(0, 32) + '…' : t)

const AIDE = 'Prompt Vernier 1.3.0 · Command Code · Mémoire locale selon le sujet. Pour l’écarter, dicte « sans mémoire ». Relis avant d’envoyer. « Original » te rend ton texte.'

const citer = valeurs => valeurs.map(v => `« ${abrege(v)} »`).join(', ')

/** Ce que le contrôle a vu. Trois éléments au plus en clair, le reste se déplie. */
function alerte(cle, valeurs, phrase, resume) {
  if (!valeurs?.length) return null
  const props = { key: cle, className: 'pv-verifier' }
  if (valeurs.length <= 3) return h('span', props, phrase(citer(valeurs), valeurs.length > 1))
  return h('details', props, h('summary', null, resume(valeurs.length)), h('div', null, citer(valeurs)))
}
const alertes = l => (l.modifie ? [] : [
  alerte('verifier-' + l.jeton, l.verifier, (v, n) => `À vérifier : ${v} n’y ${n ? 'sont' : 'est'} plus`, n => `À vérifier : ${n} éléments absents`),
  alerte('revenus-' + l.jeton, l.revenus, v => `Tu l’avais corrigé : ${v}`, n => `${n} valeurs que tu avais corrigées`),
  alerte('ajoutes-' + l.jeton, l.ajoutes, v => `Pas dans ta dictée : ${v}`, n => `${n} éléments absents de ta dictée`)
])

/** « Amélioré par DeepSeek · 2 angles morts traités » : le détail au survol, aucun choix à faire. */
function reussite(l) {
  if (l.modifie) return null
  if (l.intact) return mot('Déjà clair, gardé tel quel', 'pv-fait')
  const n = l.angles?.length ?? 0
  const titre = [
    [l.modele, l.reflexion && 'réflexion élevée', 'ton abonnement Command Code'].filter(Boolean).join(', '),
    ...(l.angles ?? []).map(a => '• ' + a.texte)
  ].join('\n')
  if (l.memoire) return mot(`🧠 Mémoire · ${l.moteur}`, 'pv-fait', titre + '\nRepères ajoutés depuis le profil local, à relire avant envoi.')
  if (l.precision) return mot(`Précisé · ${l.moteur}`, 'pv-fait', titre)
  if (l.expert) return mot(`Mission d’expert · ${l.moteur}`, 'pv-fait', titre)
  return mot(`Amélioré par ${l.moteur}` + (n ? ` · ${n} angle${n > 1 ? 's' : ''} mort${n > 1 ? 's' : ''} traité${n > 1 ? 's' : ''}` : ''), 'pv-fait', titre)
}

const ETAPES = { ecrit: 'écrit', reprend: 'reprend' }

function Barre() {
  const session = useComposerSession()
  const cible = session?.sessionId ?? null
  const fil = session?.storedSessionId ?? null
  const place = useRef(null)
  useValue(host.state.profile)                                   // changer de profil change la ligne affichée
  const l = useValue($lignes).find(x => appartient(x, { cible, fil }))

  useEffect(() => {
    const m = { cible, fil }
    const neuve = place.current && !place.current.cible && !place.current.fil
    place.current = m
    montes.add(m)
    if (neuve && (cible || fil)) adopter(m)
    return () => {
      montes.delete(m)
      for (const x of $lignes.get()) if (appartient(x, m)) vus.delete(x.jeton)
    }
  }, [cible, fil])

  useEffect(() => {
    if (!l) return
    surveiller(l.jeton)                                           // un ancien essai ne traîne pas sur un champ neuf
    const t = setInterval(() => surveiller(l.jeton), 1000)
    return () => clearInterval(t)
  }, [l?.jeton, l?.phase, cible, fil])

  const relancer = (texte, titre) => bouton('✨ ' + texte, () => ameliorer(place.current ?? { cible, fil }), titre)
  const reprendre = jeton => bouton('Reprendre ma dictée', () => basculer(jeton), 'Remet ta dictée dans le champ, mot pour mot')

  const neutre = () => [relancer('Améliorer', AIDE)]
  const contenu = {
    travail: () => [
      mot([h('span', { key: 'e', className: 'pv-etoile' }, '✨'), ` ${l.nom || 'DeepSeek'} ${ETAPES[l.quoi] ?? 'réfléchit'}…`], 'pv-travail'),
      bouton('Annuler', () => annuler(l.jeton), 'Garde ta dictée telle quelle', true)
    ],
    pret: () => l.attente
      ? [mot('Ton prompt est prêt.'), bouton('Mettre le prompt', () => { compose = false; deposer(l.jeton, true) })]
      : [
          mot(l.vide ? 'Ton prompt est prêt.' : 'Ton prompt est prêt, mais tu as changé le texte entre-temps.'),
          bouton('Mettre le prompt', () => deposer(l.jeton, true), l.vide ? undefined : 'Ton texte actuel restera sous « Original »'),
          l.vide ? reprendre(l.jeton) : bouton('Garder mon texte', () => retirer(l.jeton), undefined, true)
        ],
    fait: () => [
      reussite(l),
      l.intact ? null : bouton('Original', () => basculer(l.jeton), 'Retrouve ta dictée mot pour mot'),
      l.modifie ? relancer('Améliorer', AIDE) : relancer('Refaire', 'Repart de ta dictée et cherche une version plus forte'),
      ...alertes(l)
    ],
    original: () => [
      bouton('Version améliorée', () => basculer(l.jeton), 'Remet le prompt amélioré'),
      relancer('Améliorer', AIDE)
    ],
    erreur: () => [
      mot(l.message, 'pv-erreur'), mot('Ton texte n’a pas bougé.'),
      relancer('Réessayer', AIDE), bouton('Fermer', () => retirer(l.jeton), undefined, true)
    ],
    info: () => [
      relancer('Améliorer', AIDE), mot('Dicte ou écris ta demande, puis clique.'),
      l.avant ? bouton('Reprendre ma dictée', () => { retirer(l.jeton); modifier(l.avant.jeton, { vide: true }); basculer(l.avant.jeton) }) : null
    ]
  }[l?.phase] ?? neutre

  return h('div', { className: 'pv', 'data-prompt-vernier': '14', role: 'status', 'aria-live': 'polite' },
    h('style', null, STYLE),
    l?.vide && l.phase !== 'pret' ? [relancer('Améliorer', AIDE), reprendre(l.jeton)] : contenu())
}

export default {
  id: ID,
  name: '✨ Améliorer',
  description: 'Un clic réécrit ta dictée à sa place et y traite ses angles morts. DeepSeek, par ton abonnement Command Code.',
  register(ctx) {
    vivant = true
    // Après un rechargement : un travail récent est rejoint, un travail oublié ne réécrit rien des heures plus tard.
    // Une ligne « + Angle mort » laissée par la version 8 n'a rien réécrit : elle n'a plus d'objet.
    // Un « Refaire » oublié rend la version d'avant, avec son « Original ».
    const lire = () => ctx.storage.get('lignes', []) || []
    $lignes.set(lire().map(l => (l.phase === 'travail' && Date.now() - l.t >= LIAISON ? l.avant : l))
      .filter(l => l && !l.direct && Date.now() - l.t < 864e5))
    // Le stockage est commun aux fenêtres : chacune n'y change que les lignes des champs qu'elle a affichés.
    const connus = new Set(), miens = new Set()
    const connaitre = l => { for (; l; l = l.avant) connus.add(l.jeton) }
    $lignes.get().forEach(connaitre)
    memoriser = lignes => {
      const stock = lire()
      for (const l of lignes) {
        connaitre(l)
        if ([...montes].some(m => appartient(l, m))) miens.add(l.jeton)
      }
      const utiles = lignes.map(l => (!miens.has(l.jeton) ? stock.find(x => x.jeton === l.jeton)
        : ['info', 'erreur'].includes(l.phase) ? l.avant : l))
      const autres = stock.filter(x => !connus.has(x.jeton))
      try { ctx.storage.set('lignes', [...utiles, ...autres].filter(Boolean).sort((a, b) => b.t - a.t).slice(0, RETENUS)) } catch { /* mémoire du navigateur pleine : rien d'essentiel */ }
    }
    for (const l of $lignes.get()) if (l.phase === 'travail') suivre(l.jeton)

    ctx.onEvent(`plugin.${ID}.etape`, ({ payload }) => {
      if (trouver(payload?.jeton)?.phase === 'travail') modifier(payload.jeton, { nom: payload.nom, quoi: payload.quoi })
    })
    const ecouteurs = {
      compositionstart: () => { compose = true }, compositionend: () => { compose = false },
      input: saisie
    }
    for (const [nom, f] of Object.entries(ecouteurs)) window.addEventListener(nom, f, true)
    ctx.onDispose(() => {
      vivant = false
      memoriser = () => {}
      for (const [nom, f] of Object.entries(ecouteurs)) window.removeEventListener(nom, f, true)
    })

    ctx.register({ id: 'barre', area: COMPOSER_AREAS.top, order: 35, render: () => h(Barre) })
    const action = { id: `${ID}.lancer`, label: '✨ Améliorer mon prompt', run: depuisLeClavier }
    ctx.register({ id: 'palette', area: PALETTE_AREA, data: { ...action, keywords: ['améliorer', 'prompt', 'dictée', 'vernier'] } })
    ctx.register({ id: 'raccourci', area: KEYBINDS_AREA, data: { ...action, category: 'Prompt Vernier', defaults: ['mod+shift+e'] } })
  }
}
