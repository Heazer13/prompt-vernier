"""Optional local cues for French drafts (SPDX-License-Identifier: AGPL-3.0-only).

Only read the plugin's opt-in settings, never a global memory store. The
configuration selects fixed phrases. No user text or rule is interpolated.
"""
from __future__ import annotations

import json
import re

from .portee import simple

_MARK = '\n\nRepères mémoire : '
# Each group supplies its own conflict check. An explicit choice wins.
_GROUPS = {
    'public': (r'public|niveau|debutant|novice|expert|specialiste|avance|initie|enfant|adulte', {
        'debutant': 'public débutant', 'avance': 'public avancé'}),
    'support': (r'papier|imprim|ecran|mobile|telephone|ordinateur|tablette|web|affiche|support', {
        'mobile': 'lecture sur mobile', 'papier': 'lecture sur papier'}),
    'mesures': (r'\d|mesure|unite|poids|metric|metriqu|pouce|gramme|tasse|imperial', {
        'metriques': 'unités métriques', 'imperiales': 'unités impériales'}),
    'format': (r'etapes?|tableau|liste|paragraphe|format|texte suivi|sans puces', {
        'etapes': 'explication pas à pas', 'tableau': 'comparaison en tableau'}),
}
_SKIP = re.compile(
    r'^\s*/|[<>]|```|@file|\{\{|https?://|\b(?:mot pour mot|recopie|tradui\w*|'
    r'transcri\w*|orthographe|tel quel|sans ajout|uniquement|seulement|sans personnalisation|'
    r'generique|en general|pas pour moi|cette fois|finalement|plutot que|ne change|'
    r'ne modifie|ne rajoute|ne touche|pas de rappel|en une phrase|en un mot|'
    r'envoi\w*|publie\w*|partage\w*|transmet\w*|post[eé]\w*|redige\w*|ecris|'
    r'courriel|mail|message a|pour (?:un|une|mon|ma|mes|son|sa|ses|leur|elle|lui|eux)\b)')


def exclue(texte):
    """An explicit opt-out also suppresses the recent thread and previous rewrite."""
    return bool(re.search(
        r'\b(?:sans|ignore|oublie|hors|ne |pas de |n.utilise|n.emploie)[^.!?\n]{0,48}'
        r'\b(?:memoire|souvenirs?|historique|contexte|preferences?|profil|personnalisation)\b', simple(texte)))


def pour_tiers(texte):
    # « pour ma collègue » et « pour une collègue » ont la même portée.
    t = ' '.join(simple(texte).replace('œ', 'oe').split())
    return bool(re.search(
        r"\b(?:au nom d(?:e|'\w+)|pour le compte d(?:e|'\w+)|autre personne|"
        r"pour (?:elle|lui|eux|elles|quelqu.un|un tiers)|"
        r"pour (?:mon|ma|mes|notre|nos|une?|des) "
        r"(?:amie?|femme|mari|frere|soeur|pere|mere|parent|collegue|cliente?|voisine?)s?)\b", t))


def enlever(texte):
    return texte.split(_MARK, 1)[0]


def _unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate setting')
    return dict(pairs)


def choisir(home, texte):
    """At most two cues from the one matching topic, or nothing on ambiguity."""
    t = simple(texte).strip()
    if exclue(t) or pour_tiers(t) or _SKIP.search(t) or _MARK.strip() in texte:
        return ()
    data = home / 'plugin-data'
    dossier = data / 'ameliorer-brouillon'
    fichier = dossier / 'memory.local.json'
    try:
        if any(p.is_symlink() for p in (data, dossier, fichier)) or not fichier.is_file():
            return ()
        with fichier.open('rb') as f:
            raw = f.read(8193)
        if len(raw) > 8192:
            return ()
        rules = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
        if not isinstance(rules, dict) or len(rules) > 32:
            return ()
        matches = []
        for key, prefs in rules.items():
            if not re.fullmatch(r'[\w -]{3,48}', key) or not key.strip():
                return ()
            if not isinstance(prefs, dict) or not 1 <= len(prefs) <= 2:
                return ()
            for group, value in prefs.items():
                if group not in _GROUPS or not isinstance(value, str) or value not in _GROUPS[group][1]:
                    return ()
            if re.search(r'(?<!\w)' + re.escape(simple(key)) + r'(?!\w)', t):
                matches.append(prefs)
    except (OSError, ValueError, RecursionError):
        return ()
    if len(matches) != 1:
        return ()
    return tuple(_GROUPS[k][1][v] for k, v in matches[0].items() if not re.search(_GROUPS[k][0], t))


def _precision(t, resultat):
    if re.search(r'\b(?:sans|pas de|aucun|ne fais pas|ne calcule|ne teste|ne compare|juste)\b', t):
        return ''
    if (re.search(r'\b(?:quotas?|jetons?|credits?|tokens?)\b', t)
            and re.search(r'amelior|vernier|prompt|command code|hermes', t)
            and re.search(r'\b(?:clics?|cliqu\w*|bouton)\b', t)
            and re.search(r'combien|consomm|cout|utilis|depens', t)
            and not re.search(r'pourcentage|%|cent clics|100 clics', resultat)):
        return ('Isole un clic réel par son heure, son modèle et ses jetons, sans recompter la réflexion. '
                'Rapporte son coût à chaque plafond comparable en pourcentage, puis estime le coût de cent '
                'clics identiques. Distingue usage et facturation ; signale toute donnée manquante.')
    if (re.search(r'\b(?:prompts?|dictee)\b', t) and re.search(r'amelior|reecrit|reformul', t)
            and re.search(r'insatisfait|pas satisfait|decu|pas mieux|n.apporte|inutile', t)
            and re.search(r'compare|evalue|mesure|verifie|teste', t)
            and not re.search(r'aveugle|anonym', resultat)):
        return ('Compare les réponses à l’aveugle, à modèle, contexte et pièces identiques. '
                'Précise ce que chaque réponse permet de faire. Si seule la forme change, compte une égalité.')
    return ''


def integrer(r, texte, faits):
    """Append local cues only after a successful, non-literal rewrite."""
    t = simple(texte).strip()
    if (not r['ok'] or r['intact'] or r['a_verifier'] or r['rejets'] or exclue(t)
            or _SKIP.search(t) or _MARK.strip() in texte or _MARK.strip() in r['prompt']):
        return r
    y = r['prompt']
    normal = simple(y)
    extra = _precision(t, normal)
    cues = [cue for cue in faits if simple(cue) not in normal]
    if extra:
        y = y.rstrip() + '\n\n' + extra
    if cues:
        y = y.rstrip() + _MARK + ' ; '.join(cues) + '.'
    if len(y) <= 60000:
        r.update(prompt=y, memoire=len(cues), precision=bool(extra))
    return r
