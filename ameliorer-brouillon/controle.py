"""Ce que la réécriture n'a pas le droit de perdre, de ressusciter ou d'inventer.

Tout se calcule ici, sans appel. Un doute est signalé à la personne, il ne bloque jamais le texte :
le motif reconnaît des formes, il ne comprend pas la phrase.
"""
from __future__ import annotations

import re

from .texte import _plat

# ─── Nombres, en chiffres ou en lettres ─────────────────────────────────────

_UNITES = {m: i for i, m in enumerate('zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize'.split())}
_UNITES['une'] = 1
_DIZAINES = {'vingt': 20, 'vingts': 20, 'trente': 30, 'quarante': 40, 'cinquante': 50, 'soixante': 60, 'septante': 70,
             'huitante': 80, 'octante': 80, 'nonante': 90}
_LOTS = {'dizaine': 10, 'douzaine': 12, 'quinzaine': 15, 'vingtaine': 20, 'trentaine': 30, 'quarantaine': 40,
         'cinquantaine': 50, 'soixantaine': 60, 'centaine': 100, 'millier': 1000}
_HEURES = {'midi': 12, 'minuit': 0, 'demi': 30, 'demie': 30, 'quart': 15, 'quarts': 45}
_MOTS = {*_UNITES, *_DIZAINES, 'cent', 'cents', 'mille', 'million', 'millions'}
_JETON = re.compile(r'\d+|[^\W\d_]+')
_UNITE = re.compile(r'\s*(?:€|%|euros?\b|h\b|heures?\b|jours?\b|minutes?\b|semaines?\b|mois\b|ans?\b|kilos?\b|kg\b|grammes?\b|litres?\b|'
                    r'm[èe]tres?\b|kilom[èe]tres?\b|km\b|pour cent\b|personnes?\b|places?\b|degr[ée]s?\b|pages?\b)', re.I)


def nombres_dits(texte: str) -> list[tuple[int, int, int]]:
    """(valeur, début, fin) de chaque nombre écrit en lettres : « sept cent cinquante » → 750."""
    trouves, mil, cent, reste, genre, debut, fin = [], 0, 0, 0, '', None, 0

    def clore():
        nonlocal mil, cent, reste, genre, debut
        if debut is not None:
            trouves.append((mil + cent + reste, debut, fin))
        mil, cent, reste, genre, debut = 0, 0, 0, '', None

    for m in _JETON.finditer(texte):
        mot = _plat(m.group())
        colle = debut is not None and re.fullmatch(r'[ \u00a0-]{1,2}', texte[fin:m.start()])
        if mot == 'et' and colle and genre == 'dizaine' and re.match(r'[ -](?:une?|onze)\b', texte[m.end():], re.I):
            fin = m.end()
            continue
        if mot not in _MOTS or mot == 'cent' and re.search(r'(?i)\bpour\s+$', texte[:m.start()][-8:]):
            clore()
            continue
        if not colle:
            clore()
        if mot in ('vingt', 'vingts') and genre == 'unite' and reste == 4:
            reste, genre = 80, 'dizaine'
        elif mot in _UNITES:
            v = _UNITES[mot]
            suit = (genre in ('', 'cent', 'mille') or genre == 'dizaine' and (v < 10 or 10 <= v <= 16 and reste in (60, 80))
                    or genre == 'dix' and 7 <= v <= 9)
            if not suit:
                clore()
            reste, genre = reste + v, 'dix' if v == 10 else 'unite'
        elif mot in _DIZAINES:
            if genre not in ('', 'cent', 'mille'):
                clore()
            reste, genre = reste + _DIZAINES[mot], 'dizaine'
        elif mot.startswith('cent'):
            if genre not in ('', 'mille', 'unite') or reste > 9:
                clore()
            cent, reste, genre = 100 * (reste or 1), 0, 'cent'
        elif mot == 'mille':
            if mil % 1_000_000:
                clore()
            mil, cent, reste, genre = mil + 1000 * ((cent + reste) or 1), 0, 0, 'mille'
        else:
            mil, cent, reste, genre = 1_000_000 * ((mil + cent + reste) or 1), 0, 0, 'mille'
        debut = m.start() if debut is None else debut
        fin = m.end()
    clore()
    return trouves


def _coller(texte: str) -> str:
    return re.sub(r'(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))', '', texte)


def valeurs(texte: str) -> set[int]:
    """Tous les nombres d'un texte, quelle que soit leur écriture."""
    texte = _coller(texte)
    mots = set(re.findall(r'[^\W\d_]+', _plat(texte)))
    return ({int(n) for n in re.findall(r'\d+', texte) if len(n) < 19} | {v for v, _, _ in nombres_dits(texte)}
            | {v for m, v in {**_LOTS, **_HEURES}.items() if m in mots or m + 's' in mots})


def nouveaux_nombres(texte: str, source: str) -> list[str]:
    """Nombres du texte absents de la source. « Deux côtés » ou « 1. » en tête de ligne ne sont pas des inventions."""
    texte = re.sub(r'(?m)^[ \t]*\d{1,2}[.)](?= )', '', texte)
    connus = valeurs(source)
    return [str(v) for v in sorted(valeurs(texte) - connus) if v > 2]


# ─── Ce qui était dicté et n'y est plus ─────────────────────────────────────

_RECTIF = re.compile(r"(?i)^(?:\s+[\wà-ÿ'’-]+){0,3}?[\s.,;:!?…]*(?:(?:enfin|ah|euh|oh|mais|bah|ben)[\s,]+)*"
                     r"(?:non|pardon|plut[oô]t|finalement|en fait|je veux dire|attends?|enfin)\b")
_LIAISON = re.compile(r"(?i)^(?:[\s.,;:!?…'’]|\b(?:non|pardon|attends?|plut[oô]t|finalement|en|fait|enfin|euh|je|veux|dire|dis|c|est|ce|sera|"
                      r"on|a|dit|disons|du|de|d|la|le|les|l|à|au|aux|pour|vers|dans|chez|avec|mets?|prends?|une?|euros?)\b)*$")
_JOUR = r'lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche'
_MOIS = r'janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[ée]cembre'
_DATE = re.compile(rf'(?i)\b(?:{_JOUR}|{_MOIS})\b')
_NOM = re.compile(r'(?<=[\wà-ÿ,;:] )[A-ZÀ-Ý][\wà-ÿ-]{2,}')


def _elements(texte: str) -> list[tuple[str, object, int, int]]:
    """(genre, valeur, début, fin), dans l'ordre : nombres, jours et mois, noms propres."""
    liste = [('nombre', int(m.group()), m.start(), m.end()) for m in re.finditer(r'\d+', texte) if len(m.group()) < 19]
    liste += [('nombre', v, a, b) for v, a, b in nombres_dits(texte) if v > 2]
    liste += [('date', _plat(m.group()), m.start(), m.end()) for m in _DATE.finditer(texte)]
    liste += [('nom', _plat(m.group()), m.start(), m.end()) for m in _NOM.finditer(texte) if not _DATE.fullmatch(m.group())]
    return sorted(liste, key=lambda e: e[2])


def _unite(texte: str, fin: int) -> str:
    """Le mot qui suit un nombre : « 30 euros, enfin 25 personnes » n'est pas une correction."""
    m = re.match(r'\s*([^\W\d_]+|€|%)', texte[fin:fin + 30])
    mot = {'€': 'euros'}.get(m[1], _plat(m[1])) if m else ''
    return '' if mot not in ('euros', 'euro') and _LIAISON.match(mot) else mot


def _corriges(texte: str) -> dict[int, tuple]:
    """Position d'un élément rectifié à l'oral → l'élément qui le remplace. « 14, enfin non, 16 »."""
    elements, trouves = _elements(texte), {}
    for i, (genre, valeur, _, fin) in enumerate(elements):
        rectif = _RECTIF.match(texte[fin:fin + 70])
        if not rectif:
            continue
        for suivant in elements[i + 1:]:
            if suivant[2] < fin + rectif.end():
                continue
            if suivant[2] - fin > 90:
                break
            if suivant[0] == genre and suivant[1] == valeur:
                continue  # « treize, non, pas treize, douze »
            if suivant[0] == genre:
                a, b = _unite(texte, fin), _unite(texte, suivant[3])
                meme = genre != 'nombre' or not a or not b or a.startswith(b) or b.startswith(a)
                entre = re.sub(r'(?i)\bpas\s+' + re.escape(texte[elements[i][2]:fin]), '', texte[fin + rectif.end():suivant[2]])
                if meme and _LIAISON.match(entre):
                    trouves[elements[i][2]] = suivant
                break
    return trouves


def _ecartes(texte: str) -> set:
    """Valeurs qu'elle écarte elle-même : « pas trente, plutôt vingt »."""
    return {valeur for _, valeur, debut, _ in _elements(texte) if re.search(r'(?i)\bpas\s+$', texte[:debut][-8:])}


def disparus(original: str, sortie: str) -> list[str]:
    """Nombres, noms, citations et chemins de la dictée absents du texte, hors corrections orales. Informatif."""
    original, sortie = _coller(original), _coller(sortie)
    plat, presents, corriges = _plat(sortie), valeurs(sortie) | {v for v in _ecartes(original) if isinstance(v, int)}, _corriges(original)
    manque = []
    # Une liste transformée en phrase ne perd pas une quantité si l’action est reprise.
    numeros = list(re.finditer(r'(?m)^[ \t]*(\d{1,3})[.)][ \t]+([^\n]+)',original))
    puces = set()
    if len(numeros)>=3 and [int(p[1]) for p in numeros]==list(range(1,len(numeros)+1)):
        for p in numeros:
            mots=_plat(p[2]).strip(' .!?;').split()
            if len(mots)>=5 and ' '.join(mots[1:]) in plat:puces.add(p.start(1))

    def perdu(debut, fin):
        if debut in puces:return
        # Une rectification remplace la donnée d'avant, jamais celle d'après, et seulement si elle est bien là.
        suivant = corriges.get(debut)
        if suivant is None or (suivant[1] not in presents if suivant[0] == 'nombre' else suivant[1] not in plat):
            manque.append((debut, fin, original[debut:fin].strip()))

    for m in re.finditer(r'\d+(?:[.,]\d+)?(?:\s?(?:€|euros?|%|h\b|heures?|jours?|minutes?|kg|ans?))?', original):
        if any(len(c) < 19 and int(c) not in presents or len(c) >= 19 and c not in sortie for c in re.findall(r'\d+', m.group())):
            perdu(m.start(), m.end())
    for valeur, debut, fin in nombres_dits(original):
        unite = _UNITE.match(original[fin:fin + 14])
        figure = re.match(r'\s*(?:fois|mille|trucs?|choses?)\b', original[fin:fin + 10], re.I) and not unite
        if valeur not in presents and not figure and not _reprise_plus_loin(original, fin) and (unite and valeur > 2 or valeur >= 10):
            avant = len(manque)
            perdu(debut, fin)
            if len(manque) > avant and unite:
                manque[-1] = (debut, fin, original[debut:fin + unite.end()].strip())
    for m in _NOM.finditer(original):
        if _plat(m.group()) not in plat:
            perdu(m.start(), m.end())
    serre = lambda t: re.sub(r'\W+', ' ', _plat(t)).strip()
    for m in re.finditer(r'«\s*([^»\n]{2,200}?)\s*»|“([^”\n]{2,200})”|"([^"\n]{2,200})"', original):
        cite = next(g for g in m.groups() if g)
        if serre(cite) not in serre(sortie):
            manque.append((m.start(), m.end(), cite))
    for m in re.finditer(r'https?://[^\s<>"«»]+[^\s<>"«».,;:!?)]|(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,80}\.[\w.]{0,40}\w|(?<![\w/])(?:~|\.{1,2})?/[\w.-]+(?:/[\w.-]+)+'
                         r'|\b[\w-]{1,120}\.(?:pdf|docx?|xlsx?|csv|txt|md|py|js|ts|html?|css|json|ya?ml|png|jpe?g|mp[34]|mov|zip)\b', original):
        if m.group() not in sortie:
            manque.append((m.start(), m.end(), m.group()))
    vus, liste, pris = set(), [], -1
    for debut, fin, mot in sorted(manque, key=lambda x: (x[0], -x[1])):
        if mot.casefold() in vus or debut < pris:
            continue
        vus.add(mot.casefold())
        pris = fin
        liste.append(mot)
    # L'interface limite la place, jamais la liste des éléments à vérifier.
    return liste


def _reprise_plus_loin(original: str, fin: int) -> bool:
    """« Vingt-huit… ah si, y en a deux qui viennent, donc trente » : le compte a été refait."""
    m = re.search(r'(?i)\b(?:donc|finalement|au final|ça fait|on reste (?:à|sur))\s+(?:à |sur )?(\d+|[^\W\d_]+)', original[fin:fin + 240])
    return bool(m and (m[1].isdigit() or _plat(m[1]) in _MOTS - {'un', 'une'})
                and re.search(r'(?i)\b(?:non|si|en fait|finalement|attends?|pardon)\b', original[fin:fin + m.start() + 12]))



def revenus(original: str, sortie: str, fil: str = '') -> list[str]:
    """Une valeur qu'elle a corrigée en parlant et qui traîne encore dans le texte."""
    original, sortie = _coller(original), _coller(sortie)
    elements, liste = _elements(original), []
    presents, ailleurs = ({e[:2] for e in _elements(t)} for t in (sortie, fil))
    ecartes = _ecartes(original)
    ailleurs |= {e[:2] for e in elements if e[1] in ecartes}
    plat = _plat(sortie)
    for debut in _corriges(original):
        genre, valeur, a, b = next(e for e in elements if e[2] == debut)
        if sum(e[0] == genre and e[1] == valeur for e in elements) > 1 or (genre, valeur) in ailleurs:
            continue  # le même nombre sert aussi ailleurs dans la dictée
        if (genre, valeur) in presents if genre != 'nom' else re.search(r'\b' + re.escape(str(valeur)) + r'\b', plat):
            liste.append(original[a:b])
    return list(dict.fromkeys(liste))


# ─── Actions, refus et décisions réservées ──────────────────────────────────

# Actions qui engagent la personne : en tête de phrase ou après « et », « puis », jamais dans une négation.
_ACTE = re.compile(r"(?:^|[.!?;:\n]|,| et| puis)\s*(?:\d+[.)]\s*|- *)?((?:envo(?:ie|yer)|publi(?:e|er)|achet(?:e|er)|pa(?:ie|ye|yer)|"
                   r"supprim(?:e|er)|effac(?:e|er)|command(?:e|er)|reserv(?:e|er)|deplo(?:ie|yer)|install(?:e|er)|telecharg(?:e|er)|"
                   r"contact(?:e|er)))(?:-(?:le|la|les|lui|leur))?\b(?! (?:pas|rien|jamais)\b)")
_RACINES = {'pai': 'pa[iy]', 'pay': 'pa[iy]'}
_NON_AVANT = re.compile(r"\b(?:n['’]|ne\b|pas\b|jamais\b|aucun\b|sans\b|interdi\w*\b|si\b|evit\w*\b)")
_NON_APRES = re.compile(r"(?:-\w+)?\s+(?:pas|rien|jamais|plus)\b")


# Une interaction proposée ne vaut pas accord. Recherche les formes engageantes,
# pas « engagement » au sens d'une statistique ou « engager la discussion ».
_ENGAGE = re.compile(
    r"\b(?:[stm]['’]engag(?:e(?:s|nt|r)?|eons|ez|era(?:i|s|nt)?)\s+(?:a|sur|pour)\b"
    r"|engag(?:e(?:s|nt|r)?|era(?:i|s|nt)?)\s+(?:(?:le|la|les|un|une|des|l['’])\s*[\w-]+\s+)?(?:sur|a)\b"
    r"|(?:oblig(?:e|er|ent)|contraint)\s+(?:(?:le|la|les|l['’])\s*[\w-]+\s+)?a\b"
    r"|(?:rend|rendre)\s+obligatoire\b|(?:vaut|emporte)\s+(?:engagement|acceptation|accord)\b"
    r"|(?:j['’]|nous |je )(?:promets|garantis|promettons|garantissons)\b)"
)


def engagement_ajoute(texte: str, source: str) -> bool:
    def positif(t):
        t = _plat(t)
        for m in _ENGAGE.finditer(t):
            h = re.split(r'[.;,:!?\n]', t[:m.start()])[-1][-58:]
            if re.search(r"\b(?:sans|pas|jamais|aucun|aucune|evite[rz]?|ne|non|refuse[rz]?|ni)\b|\bn['’]$", h):
                continue
            # Une friction de lecture n’engage personne à conclure un accord.
            if re.fullmatch(r'(?:oblige(?:nt)?|contraint) a', m[0]) and re.match(
                    r' (?:lire|relire|interpreter|chercher|rechercher|retaper|deviner|naviguer|defiler|recommencer|scroller|zoomer|deduire|attendre)\b', t[m.end():]):
                continue
            if m[0].startswith(('oblige', 'contraint')) and re.search(r'\b(?:ce qui|si|pourquoi)\b', h):
                continue
            yield ('engagement' if 'engag' in m[0] else 'obligation' if 'oblig' in m[0] or 'contraint' in m[0]
                   else 'promesse' if 'prom' in m[0] or 'garanti' in m[0] else 'acceptation')
    return bool(set(positif(texte)) - set(positif(source)))


def actes(texte: str, source: str) -> list[str]:
    """Actions demandées dans le texte et jamais demandées par la personne."""
    plat, source, trouves = _plat(texte), _plat(source), []
    for m in _ACTE.finditer(plat):
        racine = _RACINES.get(m[1][:3], m[1][:4])
        # Un refus, une hypothèse ou le propos d'un tiers ne donne pas une autorisation.
        autorise = False
        for o in re.finditer(r'\b' + racine + r'\w*', source):
            avant = source[max(0, o.start() - 40):o.start()]
            if _NON_AVANT.search(avant) or _NON_APRES.match(source[o.end():o.end() + 32]):
                continue
            if re.search(r"(?:^|[.!;:\n,]|\bet|\bpuis|\btu)\s*(?:l['’]|(?:le|la|les|lui|leur|me|nous)\s+)?$", avant):
                autorise = True
        if not autorise and m[1] not in trouves:
            trouves.append(m[1])
    return trouves


_REFUS = re.compile(r"\b(?:envo[iy]|publi|achet|pa[iy][ey]|supprim|effac|command[eo]|install|telecharg|contact|touche|modifi|en ligne)\w*")
_RESERVE = re.compile(r"\b(?:(?:je|on) (?:(?:le |la |les )?(?:trancher|choisir|decider)(?:ai|a|ons)\b|valide(?:rai|ra)?\b)|c['’]est moi qui (?:tranche|choisi|decide|valide)\w*|"
                      r"(?:ne )?tranche[rsz]? (?:surtout )?(?:pas|rien)\b|sans trancher|demande[- ]moi avant|me demander? avant|(?:avec )?mon accord|je veux (?:la |le |les )?voir avant)")



# Contrôle de la demande entière, après retrait des balises mais AVANT le retour
# des blocs et des citations protégés. Un ajout non signalé par le modèle peut
# introduire une action refusée sous la forme « propose-lui de ... ».
_SUGGESTION = re.compile(r"\b(?:propose|suggere|offre|invite)(?:-(?:lui|leur))?\s+(?:de |d['’]|a )(publi\w*|envoy\w*|partag\w*|achet\w*|pay\w*|reserv\w*|supprim\w*)\b")
_SPECIALITE = re.compile(r"(?i)\b(?:un|une|mon|ma|le|la)\s+(partenaire|club|professeur|prof|stage|cours|tournoi|atelier|lecon|leçon|entraîneur|entraineur|coach|séance|seance)\s+(de\s+|d['’])([a-zà-ÿ][a-zà-ÿ-]{2,})\b")


# La limitation des sources est une instruction de l'auteur, pas un enrichissement.
_BORNE = re.compile(r"\b(?:dossier|sources?|pieces?|donnees|documents?|fichiers?|informations?|preuves?|chiffres?|tableau|contrat|rapport|devis|inventaire)\b")
_RESTRICTION = re.compile(r"\b(?:n['’]invent\w*\s+(?:rien|pas|jamais|aucun\w*)|(?:sans|ne pas|ne jamais|pas de|aucun\w*|ni)\s+(?:[\w-]+\s+){0,4}(?:invent\w*|extrapol\w*|suppos\w*|non verifi\w*|ficti\w*)|ne (?:te )?(?:base|appuie|fonde)\w* (?:toi )?que sur|(?:uniquement|exclusivement|seulement) (?:sur |dans )?(?:l[ae]s?|ces|mes|ce|cette|du|tes) (?:dossier|source|piece|donnee|document|fichier|information|preuve|chiffre|tableau|rapport|devis)\w*)\b")


def conserver_frontiere(texte: str, original: str) -> str:
    """Si la restriction entière a disparu, remettre la phrase d'origine, hors citation et correction."""
    ref, plat = _plat(original), _plat(texte)
    if not texte or not _BORNE.search(ref) or not _RESTRICTION.search(ref):
        return texte
    if _BORNE.search(plat) and (_RESTRICTION.search(plat) or re.search(r"\b(?:n['’](?:affiche|annonce|ajoute|utilise|indique)|ne (?:promets|presente|mets|donne|retiens|garde|montre))\b[^.\n]{0,80}(?:pas|aucun|que|ni)\b",plat)):
        return texte
    for m in re.finditer(r"(?:^|(?<=[.!?\n]))[ \t]*([A-Za-zÀ-ÿ][^.!?\n]{7,208}[.!]?)(?=\s|$)",original):
        phrase=m[1].strip()
        p=_plat(phrase)
        if not (_BORNE.search(p) and _RESTRICTION.search(p)) or p in plat:
            continue
        if (any(s in phrase for s in ('⟦','«','»','"','`','://','<','>','@','{','}')) or re.search(
                r"\b(?:oublie|finalement|plutot|ignore|pardon|non|annule|au lieu|publi\w*|envo\w*|vend|paie|achet\w*|install\w*|supprim\w*)\b",p)
                or re.match(r"(?i)\s*(?:enfin|non|oublie|pardon|finalement|sauf|plutôt|rectification|au fait|attends)\b",original[m.end():])
                or original[:m.start()].count('«')!=original[:m.start()].count('»') or original[:m.start()].count('"')%2):
            continue
        tete,sep,reste=texte.partition('\n\n')
        return tete.rstrip()+'\n\n'+phrase+(sep+reste if sep else '')
    return texte


# « Fais comme si » est une hypothèse, même quand la ressource paraît disponible.
# Conserver la proposition précise de la personne, et uniquement celle-là.
_RESSOURCE = r"(?:(?:des?|les?|la|un|une|du|tes|mes|nos|ton|mon|notre) +|[ld]['’])?(?:crédits?|credits?|budget|moyens|temps|ressources?|quotas?|accès|acces|fonds|argent|appels?|jetons?|capacités?|droits?) +(?:de travail +)?(?:illimité(?:e?s?)|illimite(?:e?s?)|sans limite(?:s)?|infini(?:e?s?)|inépuisable(?:s)?)"
_COMME_SI = re.compile(r"\b(?:fais|raisonne|travaille|pense|agis|procède|procede) comme si tu (?:avais |disposais (?:de |d['’]))(?P<res>"+_RESSOURCE+r")\b",re.I)
_DON = re.compile(r"(?:^|(?<=[.,:;?!\n])\s*|\b(?:donc|alors) )(?P<proposition>(?:je (?:te |t['’])(?:donne|accorde|alloue|confie)|tu (?:as|disposes de|bénéficies de|beneficies de)) +(?P<res>"+_RESSOURCE+r"))\b",re.I)

def retablir_hypothese(texte, original):
    if 'comme si' not in original.lower():return texte
    source=list(_COMME_SI.finditer(original))
    if len(source)!=1 or _DON.search(original):return texte
    cas=source[0]
    def cle(s):
        return re.sub(r"^(?:(?:des?|les?|la|un|une|du|tes|mes|nos|ton|mon|notre) +|[ld]['’])",'',_plat(s.strip()))
    def reprendre(m):
        if cle(m['res'])!=cle(cas['res']):return m[0]
        debut=m[0][:m.start('proposition')-m.start()]
        h=cas[0];initiale=h[:1].upper() if m['proposition'][0].isupper() else h[:1].lower()
        return debut+initiale+h[1:]
    return _DON.sub(reprendre,texte)


def resserrer(texte: str, original: str) -> str:
    """Ne reprend que les mots de l’auteur. Aucune inférence de disponibilité ni de prix."""
    texte = retablir_hypothese(texte, original)
    ref = _plat(original)
    def garder(m):
        phrase = m[0]
        if any(s in phrase for s in ('⟦', '«', '»', '"', '://', '`')) or any(x.isdigit() for x in phrase):
            return phrase
        debut = _plat(phrase)
        ajout = _SUGGESTION.search(debut)
        if not ajout or _NON_AVANT.search(re.split(r'[,;:]',debut[:ajout.start()])[-1]):
            return phrase
        rac = {'envo':'envo', 'publ':'publ', 'part':'partag'}.get(ajout[1][:4], ajout[1][:4])
        pas = r"(?:ne\s+|n['’]|jamais\s+|sans\s+|pas\s+de\s+)(?:\w+\s+){0,2}" + rac + r"\w*"
        if (re.search(pas, ref) or re.search(rac+r"\w*\s+(?:rien|pas|jamais)\b", ref)) and not _SUGGESTION.search(ref):
            # Uniquement la recommandation ajoutée, jamais un fait ni une autre clause de l'auteur.
            if re.match(r"^\s*(?:si [^,;.!?\n]{2,90},\s*)?$", debut[:ajout.start()]) and not re.search(r"[;:]|\b(?:mais|puis|et)\b",debut[ajout.end():]):
                return ''
        return phrase
    if _SUGGESTION.search(_plat(texte)):
        texte = re.sub(r'[^.!?\n]+[.!?]?', garder, texte).strip()
    # Restituer, par exemple, « cours de céramique » si le modèle écrit seulement « cours ».
    # Éviter les compléments déterminatifs et les rectifications ; une seule spécialité non ambiguë.
    if re.search(r'(?i)\b(?:pas|sans|aucun|aucune)\s+(?:un|une|mon|ma|le|la)\s+',original[:260]):
        return texte
    for u in _SPECIALITE.finditer(original[:320]):
        nom, de, sujet = u.groups()
        if _plat(sujet) in {'son','ton','notre','votre','cette','ses','leur','leurs','mes','des','mon','une','mesure','niveau','type','plus','taille','confiance','demain','tous','chaque','travail','route','jeu','vie','longue','debut','fin','premier'} or _DATE.fullmatch(sujet) or _plat(sujet) in _plat(texte):
            continue
        if len(re.findall(r'(?i)\b'+re.escape(nom)+r"\s+d(?:e\s+|['’])", original))!=1 or re.search(r'(?i)(?:enfin|pardon|non|plutôt|oublie|finalement|à la place|remplace)\b', original[u.end():u.end()+42]) or re.match(r"(?i)\s*(?:[,-]\s*(?:enfin|non|plutôt|pardon|pas)|ou\b|et\b|/)",original[u.end():]):
            continue
        debut = original[max(0,u.start()-70):u.start()]
        if re.search(r"(?i)\b(?:pas|sans|ni|jamais|plus|aucun|aucune|exemple|éviter)\b",debut):
            continue
        if not re.search(r"(?i)\b(?:trouver|cherche[r]?|suivre|organiser|réserver|proposer|concevoir|créer|donner|rejoindre)\s+$",debut):
            continue
        motif = re.compile(r"(?i)\b"+re.escape(nom)+r"\b(?=\s+(?:de (?:son|ton|mon|même|notre|votre)\b|qui\b|avec\b|pour\b|à\b|sur\b|disponible\b|proche\b|au\b)|[.!?,;:]|$)")
        for cible in motif.finditer(texte):
            avant = texte[:cible.start()]
            # Un titre cité plus tôt n'est pas une citation encore ouverte.
            if (avant.count('«') != avant.count('»') or avant.count('“') != avant.count('”')
                    or avant.count('"') % 2 or avant.count('`') % 2 or re.search(r'(?:https?://|@)\S*$', avant)):
                continue
            texte = texte[:cible.end()]+' '+de+sujet+texte[cible.end():]
            break
        break
    return conserver_frontiere(re.sub(r'\n{3,}', '\n\n', texte), original)


def limites_perdues(original: str, sortie: str) -> list[str]:
    """Un refus lourd ou une décision qu'elle se réserve, sans plus aucune trace dans le texte."""
    plat, rendu, perdus = _plat(original), _plat(sortie), []
    if len(plat) != len(original):  # caractères qui se déplient : les extraits ne tomberaient pas juste
        original = plat

    def extrait(a, b):
        gauche = max(original.rfind(c, 0, a) for c in '.!?;,\n') + 1
        droite = min((i for c in '.!?;,\n' if (i := original.find(c, b)) >= 0), default=len(original))
        mots = original[gauche:droite].split()
        return ' '.join(mots[:9])

    for m in _REFUS.finditer(plat):
        debut = max(plat.rfind(c, 0, m.start()) for c in '.!?;,\n') + 1
        tete = plat[debut:m.start()]
        # « touche pas », « n'envoie rien », « je veux pas que tu publies », « sans rien installer » ; pas « ils vont pas payer ».
        nie = (_NON_APRES.match(plat[m.end():m.end() + 20]) and re.search(r"(?:^|\b(?:et|mais|puis|donc|surtout|tu|ne|le|la|les|lui|leur)|\bn['’]|['’])\s*$", tete)
               and not re.search(r"\b(?:il|elle|on|je|ils|elles|qui|ca)\b[^.]{0,12}$", tete)
               or re.search(r"\b(?:sans|(?:veux|faut|faudrait|dois|surtout) (?:surtout )?(?:pas|rien)|(?:de )?ne (?:surtout )?(?:pas|rien|jamais))\b(?: [\w'’]+){0,3}\s*(?:['’])?$", tete))
        # « lecture publique » n’est pas une trace de l’acte de publier.
        empreinte = m.group()[:4 if m.group().startswith('envo') else 5]
        present = re.search(r'\bpubli(?:e|ons|ais|ait|ant|cation|que[rz])', rendu) if empreinte == 'publi' else empreinte in rendu
        if nie and not present and not (m.group().startswith('pa') and re.search(r'\bpa[iy]', rendu)):
            perdus.append(extrait(m.start(), m.end()))
    if (m := _RESERVE.search(plat)) and not re.search(r"\b(?:tranch|choisi|decid|valid|demande[- ]moi|accord|avant de|voir avant|montre)", rendu):
        perdus.append(extrait(m.start(), m.end()))
    return list(dict.fromkeys(p for p in perdus if p))


# ─── Défauts de fond : la réécriture n'en est pas une ───────────────────────

_ORAL = re.compile(r"\b(?:euh|ben|bah|bon|hein|genre|du coup|en fait|enfin|voilà|non pardon|je sais pas|tu vois)\b", re.I)
_PREMIERE = re.compile(r"\b(?:j['’]|m['’]|je\b|me\b|moi\b|mon\b|ma\b|mes\b|nous\b|notre\b|nos\b)")


def longue_orale(texte: str) -> bool:
    """Une longue dictée brouillonne : la rendre telle quelle serait ne rien faire."""
    return len(texte.split()) > 120 and len(_ORAL.findall(texte)) >= 3


def _suites(texte: str, n: int = 5) -> list[tuple]:
    mots = re.findall(r'\w+', _plat(texte))
    return [tuple(mots[i:i + n]) for i in range(len(mots) - n + 1)]


def meme_texte(a: str, b: str) -> bool:
    return re.findall(r'\w+', _plat(a)) == re.findall(r'\w+', _plat(b))


def recopie(dictee: str, texte: str) -> bool:
    """La dictée presque mot pour mot, même suivie d'une phrase en plus."""
    suites, connues = _suites(texte), set(_suites(dictee))
    return bool(suites) and len(suites) > 0.8 * len(_suites(dictee)) and sum(s in connues for s in suites) > 0.85 * len(suites)


def voix_inversee(dictee: str, texte: str) -> bool:
    """« Ma cliente » devenu « ta cliente » : l'assistant croirait que l'histoire est la sienne."""
    d, t = _plat(dictee), _plat(texte)

    def liens(s, possessif, pronom):
        return set(re.findall(rf"\b(?:{possessif}) (\w{{3,}})", s)) | {'a ' + v for v in re.findall(rf"\b{pronom}['’]a (\w{{3,}})", s)}
    miens, tiens = liens(d, 'mon|ma|mes', 'm'), liens(t, 'ton|ta|tes', 't')
    inverses = (miens & tiens) - liens(d, 'ton|ta|tes', 't') - liens(t, 'mon|ma|mes', 'm') - {'avis', 'cote', 'tour'}
    return len(inverses) >= 2 or bool(inverses) and not _PREMIERE.search(t)


def repond(dictee: str, texte: str) -> bool:
    """Le modèle a écrit le message ou la réponse au lieu de la demande."""
    debut = texte.lstrip()[:60]
    if re.match(r"(?i)(?:bien s[uû]r|d['’]accord|avec plaisir|je comprends|tr[èe]s bien)\s*[,.!:]", debut) and not dictee.lstrip()[:12].casefold() == debut[:12].casefold():
        return True
    return bool(re.match(r"(?:Bonjour|Bonsoir|Salut|Coucou|Cher|Chère|Madame|Monsieur)\b[^.!?]{0,40},\s", debut + ' ')
                and re.search(r"(?i)\b(?:[ée]cri[stv]\w*|r[ée]dige\w*|r[ée]pond\w*|message|mail|courrier|lettre|mot pour)\b", dictee)
                and not re.match(r"(?i)\W*(?:bonjour|bonsoir|salut|coucou|cher|chère|madame|monsieur)", dictee))
