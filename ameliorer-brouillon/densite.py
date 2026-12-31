"""Indice consultatif français, après fusion. Zéro I/O, aucune décision de rejet.

L'appelant indique qu'il s'agit bien d'un travail ouvert à enrichir. La chaîne
vide signifie « pas de conseil », jamais « prompt validé ».
"""
from __future__ import annotations

import re
import unicodedata

HABILLAGE = ("Retire mentalement le rôle et les conseils réutilisables ailleurs. "
             "Fais plutôt travailler le destinataire sur la matière de la demande, sans élargir le mandat.")
LIEN = ("Rattache l'apport au problème précis de la dictée : que ferait un praticien sur cet objet, "
        "et qu'est-ce que cela changerait pour moi ? Ne présume ni faits ni autorisations.")
TRACE = ("Quand cela sert la demande, fais reconnaître dans le résultat même ce qui montrerait "
         "que le geste a marché ou ferait changer de piste. N'ajoute pas une rubrique de contrôle.")


def _normaliser(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.casefold())
                   if not unicodedata.combining(c)).replace('œ', 'oe')


def _racine(m):
    return (m[:-1] if len(m) > 3 and m.endswith('s') else m)[:6]


# Contre-exemples inventés, sans métier : estimer le bruit de fond, pas une
# liste de mots à obtenir. Même un verbe fréquent peut gouverner un vrai geste.
_FOND = """
Tu es spécialiste, expert expérimenté. Adopte un rôle de conseiller professionnel.
Je voudrais savoir comment améliorer mon projet, trouver une idée ou une solution.
Aide-moi à choisir la meilleure option pour mon cas. Analyse mes besoins et mon contexte.
Compare les avantages et les inconvénients. Tiens compte des contraintes et des risques.
Évalue les alternatives selon des critères pertinents puis justifie ta recommandation.
Propose un plan d'action concret et détaillé avec les étapes et les bonnes pratiques.
Explique clairement ta méthode avec des exemples adaptés et des conseils personnalisés.
Précise les priorités et les points importants. Indique les erreurs à éviter.
Fais un test, vérifie les résultats obtenus, mesure les progrès. Donne des indicateurs de succès.
Si l'objectif n'est pas atteint, ajuste ton approche. Montre ce qui changerait la décision.
Reste précis, clair, réaliste, efficace et utile. Structure ta réponse de façon rigoureuse.
"""
_MOT = re.compile('[a-z]+')
_BRUIT = {_racine(m) for m in _MOT.findall(_normaliser(_FOND))}
_OUTILS = frozenset('''dans une des ces ses les cet son leur pour avec sans sur aux par qui que quoi dont quel
    quelle quand alors entre avant apres selon comme plus moins sous vers chez sinon aussi est sont soit
    etre ait ont peut doit faut pourra vais veux moi toi nous vous ils elles elle mes nos mon notre cette
    cela chaque meme tous tout toute bien rien pas jamais tres'''.split())
_BRUIT.update(map(_racine, _OUTILS))
_ROLE = re.compile(r"^(?:tu es|vous etes|en tant que|agis comme|joue le role|mets.toi dans la peau|role)\b[^,:;.!?\n]*[, :]?\s*")
# Indices de syntaxe, non de domaine. Plusieurs lectures sont possibles :
# consigne, infinitif, prédicat après un groupe nominal, comparaison, question…
_TETE = re.compile(r'[a-z]{2,}(?:e|s|ez|ons|er|ir|re)$')
_PRED = re.compile(r'[a-z]{2,}(?:e|it|ait|ont|ut|nd|nt|ra|at|ue)$')
_LIAISON = re.compile(r'si|quand|lorsque|qui|dont|ou|pourquoi|comment|quel(?:le)?s?|jusqu|avant|apres|plutot|contre|selon|alors|sinon|mais|sans|entre|que|puis|→')
_INVERSION = re.compile(r'(?<=[a-z])-(?:t-)?(?:il|elle|on|ils|elles|tu|vous)\b')


def _fond(m):
    r = _racine(m)
    return r if len(r) >= 3 and r not in _BRUIT and not _LIAISON.fullmatch(m) else ''


def _gestes(mots):
    for i, m in enumerate(mots):
        tete = not i or mots[i-1] in ('et', 'puis', 'tu', 'vous', 'de', 'a', 'pour', 'en', ',')
        if m not in _OUTILS and _TETE.fullmatch(m) and (tete or m.endswith(('er', 'ir', 'ez'))):
            yield i


def _trace(mots, anciens):
    # Une articulation ou un nouveau verbe ne suffit pas. On cherche une
    # propriété attribuée à une chose, ou un contraste qui porte sur un détail.
    racines = [_fond(m) for m in mots]
    for i, m in enumerate(mots):
        if i and not m.endswith('ment') and _PRED.fullmatch(m) and racines[i-1] and racines[i]:
            if not set(racines[i-1:i+1]) <= anciens:
                return True
        if _LIAISON.fullmatch(m):
            # Un connecteur seul est un indice plus faible qu'un prédicat.
            # Si l'on retire le seul synonyme possible, reste-t-il un apport ?
            nouveaux = set(racines[i+1:]) - anciens - {''}
            if len(nouveaux) > 1:
                return True
    return False


def pauvre(texte: str, original: str) -> bool:
    """Éviter une relance sur un apport riche qui s’exprime par synonymes."""
    def notions(s):return {_fond(m) for m in _MOT.findall(_normaliser(s))} - {''}
    return len(notions(texte) - notions(original)) < 8


def signal(texte: str, original: str, ajouts=(), *, ouverte: bool = False) -> str:
    """Même ordre que chantiers.plate ; ignorer l'auto-déclaration des apports.

    Retourne uniquement une suggestion fixe pour une éventuelle reprise. Ne
    jamais substituer cet indice à la fidélité, aux autorisations ou au routage.
    """
    if not ouverte or not texte.strip():
        return ''
    anciens = {_fond(m) for m in _MOT.findall(_normaliser(original))} - {''}
    if not anciens:
        return ''  # pas assez de prise lexicale pour juger
    apport = attache = False
    for bloc in re.split(r'\n\s*\n', _normaliser(texte)):
        phrases = []
        for p in re.split(r'(?<=[.!?;:])\s+|\n+', bloc):
            if p.strip():
                corps = _ROLE.sub('', p.strip(' \t-*#0123456789)'))
                phrases.append(re.findall(r'[a-z]+|,|→', _INVERSION.sub(' → ', corps)))
        for k, mots in enumerate(phrases):
            # Une juxtaposition de noms ne donne pas un mode d'emploi.
            fonds = [_fond(m) for m in mots]
            apport |= bool(set(fonds) - anciens - {''})
            for i in _gestes(mots):
                # Une fenêtre locale évite de relier un titre au dernier alinéa.
                a, b = max(0, i-7), i+16
                zone = set(fonds[a:b]) - {''}
                if not zone & anciens:
                    continue
                if zone - anciens:
                    attache = True
                # Chercher un indice distinct du verbe, y compris dans la
                # proposition qui précède ou suit. Aucune prime à la répétition.
                if (_trace(mots[i+1:b], anciens) or _trace(mots[a:i], anciens)
                        or k and _trace(phrases[k-1][-16:], anciens)
                        or k+1 < len(phrases) and _trace(phrases[k+1][:16], anciens)):
                    return ''
    return TRACE if attache else LIEN if apport else HABILLAGE
