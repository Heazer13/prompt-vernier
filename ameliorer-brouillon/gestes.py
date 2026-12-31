"""Qui fait quoi : un geste annoncé par l'auteur ou confié à un tiers ne devient jamais un ordre à l'assistant.

Trois usages, sans appel : montrer ces gestes au modèle avant qu'il écrive (chantiers.releve), rendre sa phrase
à l'auteur quand le retournement est évident (rendre), et refuser ce qui ne se répare pas (deplaces).
Seuls les gestes qui engagent sont suivis : prendre, payer, envoyer, publier, valider, trancher… Dans le doute, rien.
"""
from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

_E = r'(?:erais|erait|erai|eras|erons|erez|eront|era|er|es|ent|ez|ons|e)'
_R = r'(?:rais|rait|rai|ras|rons|rez|ront|ra|re|r)'
FAMILLES = {
    'acquerir': rf"prend(?:s|{_R})?|prenez|prennent|prennes?|pris|achet{_E}|pa[iy]{_E}|souscri(?:s|t|vez|ves?|{_R})|abonn{_E}|reserv{_E}|command{_E}",
    'envoyer': rf"envo[iy]{_E}|enver{_R}|expedi{_E}|transmet(?:s|tez|tes?|t{_R})?|transmis",
    'publier': rf"publi{_E}|post{_E}|diffus{_E}|deplo[iy]{_E}",
    'supprimer': rf"supprim{_E}|effac{_E}|resili{_E}|annul{_E}",
    'contacter': rf"contact{_E}|r?appell?{_E}|relanc{_E}|telephon{_E}",
    'signer': rf"sign{_E}",
    'valider': rf"valid{_E}|approuv{_E}",
    'trancher': rf"tranch{_E}|decid{_E}|choisi(?:s|t|ssez|sses?|{_R})?",
    'installer': rf"install{_E}",
    'recruter': rf"embauch{_E}|recrut{_E}",
    'filmer': rf"film{_E}|enregistr{_E}",
}
_V = '(?:' + '|'.join(FAMILLES.values()) + ')'
_IMPERATIF = (r'(?:prends|prenez|achetez?|paie|paye|payez|souscris|souscrivez|abonnez?|reservez?|commandez?|envoie|envoyez|expediez?|transmets|transmettez|'
              r'publiez?|postez?|diffusez?|deploie|deployez|supprimez?|effacez?|resiliez?|annulez?|contactez?|r?appelle|r?appelez|relancez?|telephonez?|'
              r'signez?|validez?|approuvez?|tranchez?|decidez?|choisis|choisissez|installez?|embauchez?|recrutez?|filmez?|enregistrez?)')
_CLIT = r"(?:(?:ne|me|te|se|le|la|les|lui|leur|y|en|nous|vous)\s+|(?:n|m|t|s|l)'\s*)*"
_ADV = r"(?:(?:pas|plus|rien|jamais|deja|surtout|moi-meme|juste|bien|aussi|donc|ensuite|toujours|peut-etre|d'abord)\s+)*"
_AUX = rf"(?:(?P<aux>vais|vas|va|veux|veut|voudrais|voudrait|compte|dois|doit|devra|devras|devrai|peux|peut|pourrai|pourrais|pourras|prefere|ai|as|a|aurai)\s+{_ADV}{_CLIT})?"
_METIERS = (r"associee?|comptable|cliente?|mari|femme|frere|soeur|mere|pere|collegue|patronn?e?|cheff?e?|avocate?|graphiste|developpeu(?:r|se)|equipe|"
            r"banque|ecole|mairie|prof|professeure?|coach|amie?|cousine?|fils|fille|voisine?|partenaire|direct(?:eur|rice)|proprietaire|notaire|medecin|"
            r"bureau|tresori(?:er|ere)|presidente?|redact(?:eur|rice)|assistante?|stagiaire|imprimeu(?:r|se)|fournisseur")

_MOI = re.compile(rf"(?P<sujet>\bje\s+|\bj'\s*)(?P<clit>{_CLIT}){_AUX}(?P<verbe>{_V})\b")
_CEST = re.compile(rf"\bc'est\s+(?P<sujet>[\w' -]{{2,32}}?)\s+qui\s+(?P<clit>{_CLIT}){_AUX}(?P<verbe>{_V})\b")
_CESTA = re.compile(rf"\bc'est (?:a|au)\s+(?P<sujet>[\w' -]{{2,32}}?)\s+(?:de |d')(?P<clit>{_CLIT})(?P<aux>)(?P<verbe>{_V})\b")
_TIERS = re.compile(rf"\b(?P<sujet>(?:mon|ma|mes|notre|le|la|l'|son|sa)\s*(?:{_METIERS}))\s+(?P<clit>{_CLIT}){_AUX}(?P<verbe>{_V})\b")
_PRENOM = re.compile(rf"\b(?P<sujet>[a-z][a-z-]{{2,}})\s+(?P<clit>{_CLIT}){_AUX}(?P<verbe>{_V})\b")
_TU = re.compile(rf"\b(?P<sujet>tu\s+)(?P<clit>{_CLIT}){_AUX}(?P<verbe>{_V})\b")
_NEUTRE = re.compile(rf"\b(?P<sujet>(?:il )?(?:faut|faudra(?:it)?)|peux-tu|pourrais-tu|pense(?:z)? a|oublie pas (?:de |d')|merci de|essaie de|charge-toi de|"
                     rf"aide-moi a|demande de|a toi de|je te laisse|je te charge de|je t'autorise a)\s*(?P<clit>{_CLIT})(?P<aux>)(?P<verbe>{_V})\b")
_ORDRE = re.compile(rf"(?P<tete>^|[.!?;:,\n(]|\b(?:et|puis|alors|donc|ensuite|mais|apres|aussi|bon|enfin|sinon))[ \t\n]*(?:\d{{1,2}}[.)][ \t]*|[-•][ \t]*)?"
                    rf"(?P<adv>(?:(?:puis|ensuite|surtout|donc|alors|d'abord|et)\s+)*)(?P<sujet>)(?P<clit>(?:ne\s+|n')?)(?P<aux>)(?P<verbe>{_IMPERATIF})\b(?!\s*(?::|\n|$))")
_COMMUNS = {'je', 'tu', 'il', 'elle', 'on', 'nous', 'vous', 'ils', 'elles', 'qui', 'que', 'personne', 'chacun', 'chaque', 'tout', 'cela', 'puis', 'ensuite',
            'alors', 'donc', 'mais', 'quand', 'comme', 'surtout', 'page', 'appli', 'site', 'bouton', 'apres', 'avant', 'sinon', 'enfin', 'une', 'des', 'les', 'pour', 'non'}
_VIDES = set("""les des une mon ton son mes tes ses nos vos que qui pas par sur moi toi lui est ont sont fait faire tout tous toute toutes avec pour dans sans
    aussi avant apres quand demain hier matin soir jour jours semaine mois leur leurs cette celui celle ceux meme juste seulement vraiment directement ensuite
    puis donc alors mais plus tard moi-meme toi-meme ici cela rien jamais aucun aucune entre comme chez vers quel quelle lequel laquelle deja encore bien tres
    lundi mardi mercredi jeudi vendredi samedi dimanche maintenant bientot fin fois""".split())


class Geste(NamedTuple):
    famille: str
    acteur: str          # moi, toi, neutre, autre (« c'est elle qui ») ou le nom du tiers
    objets: frozenset
    nie: bool
    debut: int           # du sujet
    verbe: tuple         # position du verbe
    fin: int             # fin du passage
    aux: str
    sur: bool = True     # faux : l'impératif pourrait dépendre d'un « je » placé avant


def aplatir(texte: str) -> str:
    """Minuscules sans accents, à longueur égale : une position ici vaut dans le texte d'origine."""
    def un(c):
        base = ''.join(x for x in unicodedata.normalize('NFKD', c.lower()) if not unicodedata.combining(x))
        return "'" if c in '’‘ʼ' else ' ' if c in '\u00a0\u202f' else base if len(base) == 1 else c
    return ''.join(un(c) for c in texte)


def _racines(texte: str) -> frozenset:
    return frozenset(m[:5] for m in re.findall(r"[a-z0-9]{3,}(?:-meme)?", texte) if m not in _VIDES)


def _famille(verbe: str) -> str:
    return next(f for f, motif in FAMILLES.items() if re.fullmatch(motif, verbe))


def _passage(plat: str, depart: int, mots: int) -> int:
    """La fin du passage : première ponctuation, ou quelques mots plus loin dans un oral sans ponctuation."""
    suite = re.match(rf"(?:[ \t]*[^\s.,;:!?\n]+){{0,{mots}}}", plat[depart:])
    return depart + (suite.end() if suite else 0)


def relever(texte: str) -> list[Geste]:
    plat, trouves, pris = aplatir(texte), [], set()

    def ajouter(m, acteur, sur=True):
        if m.span('verbe') in pris:
            return
        pris.add(m.span('verbe'))
        apres = re.sub(r"^(?:-(?:moi|toi|le|la|les|lui|leur|en|y))+", '', plat[m.end('verbe'):_passage(plat, m.end('verbe'), 8)])
        apres = re.split(r"\b(?:et|puis|mais|parce|car|tant que|avant|apres|si|quand|pour que|une fois)\b", apres)[0]
        objets = _racines(apres)
        if not objets and re.search(r"\b(?:le|la|les)\s|l'", m['clit'] or ''):  # « l'abonnement, je le prends »
            objets = _racines(re.split(r'[.!?\n]', plat[max(0, m.start() - 60):m.start()])[-1])
        entre = plat[m.start('clit'):m.start('verbe')] + ' ' + ' '.join(plat[m.end('verbe'):].split()[:1])
        nie = bool(re.search(r"\b(?:ne|pas|jamais|rien|plus)\b|\bn'|\baucun", entre))
        debut = m.start('sujet') if m['sujet'] else m.start('clit')
        trouves.append(Geste(_famille(m['verbe']), acteur, objets, nie, debut, m.span('verbe'), _passage(plat, m.end('verbe'), 12), m['aux'] or '', sur))

    for m in _MOI.finditer(plat):
        ajouter(m, 'moi')
    for motif in (_CEST, _CESTA):
        for m in motif.finditer(plat):
            nom = m['sujet'].split()[-1].split("'")[-1]
            if nom in ('elle', 'lui', 'eux', 'elles'):
                ajouter(m, 'autre')
            elif nom not in _COMMUNS and nom not in ('ca', 'ce'):
                ajouter(m, nom)
    for m in _TU.finditer(plat):
        ajouter(m, 'toi')
    for m in _NEUTRE.finditer(plat):
        ajouter(m, 'neutre')
    for m in _TIERS.finditer(plat):
        ajouter(m, m['sujet'].split()[-1].split("'")[-1])
    for m in _PRENOM.finditer(plat):
        if texte[m.start('sujet')].isupper() and m['sujet'] not in _COMMUNS and not re.fullmatch(_IMPERATIF, m['sujet']):
            ajouter(m, m['sujet'])
    for m in _ORDRE.finditer(plat):
        phrase = re.split(r'[.!?;:\n]', plat[:m.start('verbe')])[-1]
        depart = m.start('verbe') - len(phrase)
        # « la cliente choisit la date et paie » : le sujet est avant, ce n'est pas un ordre.
        elide = (m['tete'] in ('et', 'puis') and plat[m.end('verbe'):m.end('verbe') + 1] != '-'
                 and (re.search(r"\b(?:je|qui|il|elle|on|ils|elles|nous)\b|\bj'|^\s*(?:le|la|les|mon|ma|mes|notre|un|une|chaque)\s", phrase.rsplit(',', 1)[-1])
                      or any(g.acteur not in ('toi', 'neutre') and depart <= g.verbe[0] < m.start('verbe') for g in trouves)))
        ajouter(m, 'toi', not elide)
    return sorted(trouves, key=lambda g: g.verbe)


def _vise(g: Geste, s: Geste, verbe: str) -> bool:
    """Le geste du texte et celui de la dictée portent sur la même chose."""
    if g.famille != s.famille:
        return False
    if g.objets and s.objets:
        return bool(g.objets & s.objets)
    if s.objets:                                  # « Prends-le » : trop vague pour accuser
        return not verbe.startswith('pr') and g.famille not in ('valider', 'trancher')
    return g.famille not in ('valider', 'trancher', 'acquerir') or verbe.startswith(('tranch', 'pai', 'pay', 'achet'))


_VOULOIR = ('veux', 'veut', 'voudrais', 'voudrait', 'dois', 'doit', 'peux', 'peut', 'pourrais', 'pourrai', 'prefere', 'compte')
_CONSEIL = re.compile(r"\b(?:conseill\w*|recommand\w*|dis[- ]moi (?:lequel|laquelle|lesquels|quoi|quel\w*|ce que)|(?:choisis|tranche|decide) (?:pour moi|toi)|a toi de)\b")


def _meme(a: str, b: str) -> bool:
    return a == b or 'autre' in (a, b) and not {a, b} & {'moi', 'toi'}


def _comparer(texte: str, original: str) -> list[tuple[Geste, Geste]]:
    """(geste du texte, geste de la dictée) quand la même action a changé de main."""
    plat, sources = aplatir(texte), [s for s in relever(original) if s.sur]
    if _CONSEIL.search(aplatir(original)):        # « il faut que je choisisse, conseille-moi » attend une recommandation
        sources = [s for s in sources if s.famille != 'trancher' or 'rai' in aplatir(original)[s.verbe[0]:s.verbe[1]][-3:]]
    sources = [s for s in sources if not (s.famille == 'trancher' and s.acteur == 'moi' and s.aux in _VOULOIR)]
    habitude = [bool(re.search(r"\b(?:toujours|souvent|d'habitude|chaque fois|a chaque)\b", aplatir(original[s.debut:s.fin]))) for s in sources]
    sources = [s for s, h in zip(sources, habitude) if not h]
    connus, ecarts = {s.acteur for s in sources}, []
    for g in relever(texte):
        if not g.sur or g.acteur == 'neutre' or g.acteur == 'moi' and g.aux in _VOULOIR:
            continue
        proches = [s for s in sources if _vise(g, s, plat[slice(*g.verbe)])]
        # « Toi tu l'envoies pas » n'autorise rien : seul un geste vraiment confié à l'assistant l'autorise.
        interdit = [s for s in proches if g.acteur == 'toi' and s.acteur in ('toi', 'neutre') and s.nie and not g.nie]
        # Une permission sur un autre objet partage parfois les mêmes destinataires.
        refus_exact = next((s for s in interdit if g.objets and g.objets == s.objets), None)
        if refus_exact and not any(s.acteur in ('toi', 'neutre') and not s.nie and s.objets == g.objets for s in proches):
            ecarts.append((g, refus_exact))
            continue
        if any((s.acteur == 'neutre' or _meme(s.acteur, g.acteur)) and s not in interdit for s in proches):
            continue
        proches = [s for s in proches if s not in interdit]
        if not proches:
            continue
        s = max(proches, key=lambda s: len(s.objets & g.objets))
        if g.acteur == 'toi' and g.nie and not s.nie:
            continue                              # « Ne publie pas, je le ferai » protège, au contraire
        if s.acteur == 'moi' and g.acteur not in ('toi', *connus):
            continue                              # « je choisis, je paie » mimé puis attribué à l'usager de la page
        ecarts.append((g, s))
    return ecarts


def deplaces(texte: str, original: str) -> list[str]:
    """Les mots exacts de la dictée dont l'acteur a changé dans le texte."""
    return list(dict.fromkeys(original[s.debut:s.fin].strip() for g, s in _comparer(texte, original) if not (g.nie and g.acteur == 'toi')))


def rendre(texte: str, original: str) -> str:
    """« Prends l'abonnement. » redevient « Je prends l'abonnement. » avec le sujet et le verbe de la dictée.

    Uniquement une phrase qui commence par ce verbe et ne contient aucun autre ordre, et jamais depuis une hypothèse :
    sinon le texte n'est pas touché, et la dictée repart une fois avec le passage exact.
    """
    source = aplatir(original)
    for g, s in reversed(_comparer(texte, original)):
        if g.acteur != 'toi' or s.acteur in ('toi', 'autre') or g.nie != s.nie or s.aux and s.aux not in ('vais', 'va', 'ai', 'a'):
            continue
        debut, avant = g.debut, texte[:g.debut].rstrip(' \t')
        phrase = re.match(r'[^.!?\n]*', texte[g.verbe[1]:]).group()
        tete = re.split(r'[.!?;,\n]', source[:s.debut])[-1]
        if (avant and avant[-1] not in '.!?\n' or phrase.startswith('-') or re.search(r"[,;:]|\b(?:et|puis|mais)\b", aplatir(phrase))
                or re.search(r"\b(?:si|est-ce que|faut que|quand|et si|imagin\w*)\s*$", tete) or source[s.verbe[0]:s.verbe[1]].startswith(('prenne', 'pris')) and not s.aux
                or g.nie and s.aux):
            continue
        if s.acteur == 'moi':
            verbe = original[s.verbe[0]:s.verbe[1]]
            groupe = (s.aux + ' ' if s.aux else '') + verbe
            voyelle = aplatir(groupe)[0] in 'aeiouy'
            if g.nie:
                neuf = 'Je ' + ("n'" if voyelle else 'ne ') + groupe
            else:
                neuf = ("J'" if voyelle else 'Je ') + groupe
        else:
            if g.nie:
                continue
            m = re.search(r"(?:c'est\s+(?:a |au )?)?(.+?)\s*(?:\bqui\b)?\s*$", original[s.debut:s.verbe[0]].replace('’', "'"))
            nom = original[s.debut:s.verbe[0]]
            if s.aux or re.search(_CLIT + r'$', aplatir(nom)).group() or not m or source[s.verbe[0]:s.verbe[1]].endswith('er'):
                continue
            nom = re.sub(r'\s+qui\s*$', '', nom).strip()
            neuf = nom[:1].upper() + nom[1:] + ' ' + original[s.verbe[0]:s.verbe[1]]
        texte = texte[:debut] + neuf + texte[g.verbe[1]:]
    return texte

_TRANSACTION = re.compile(r"\b(?:abonnement|forfait|formule|achat|contrat|billets?|commande|place|reservation|offre|location|acompte|devis|cotisation|facture|licence|inscription|dossier|salle|chambre|paiement|souscription)\b|[€$]")
_CONDITION = re.compile(r"\b(?:si|quand|lorsque|avant que|si jamais|au cas ou|suppose que|disons que|imagine que|par exemple|ou)\s*$|[«\"]\s*$")
_RECTIFICATION = re.compile(r"\b(?:enfin non|finalement|plutot|oublie|annule|non pardon|je veux dire|rectifie|laisse tomber)\b")

def personnel_perdu(texte: str, original: str) -> bool:
    """Repérer aussi une décision retirée sans que personne d’autre ne la reprenne."""
    if not _TRANSACTION.search(aplatir(original)):return False
    entree=aplatir(original); sortie=aplatir(texte)
    if _RECTIFICATION.search(entree):return False
    resultat=relever(texte)
    for g in relever(original):
        if g.acteur!='moi' or g.famille not in ('acquerir','signer') or g.aux not in ('','vais','ai'):continue
        verbe=entree[slice(*g.verbe)]
        if verbe.endswith(('rais','rait')) or _CONDITION.search(entree[max(0,g.debut-48):g.debut]):continue
        objet=entree[g.verbe[1]:g.fin]
        if not _TRANSACTION.search(objet) or '?' in entree[g.debut:g.fin+2]:continue
        if not any(d.acteur=='moi' and d.famille==g.famille and d.nie==g.nie and
                   (_TRANSACTION.search(sortie[d.verbe[1]:d.fin]) or not d.objets or d.objets & g.objets)
                   for d in resultat):return True
    return False
