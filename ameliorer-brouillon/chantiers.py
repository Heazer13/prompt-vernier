"""Les longues dictées : plusieurs chantiers, ou une idée ouverte racontée en détail.

Avant l'appel, le code relève ce qui se perd d'habitude (qui agit, dans quel ordre, ce qui est refusé, la dernière valeur
dite) et le montre au modèle à côté de la dictée. Après l'appel, il aère et remet une condition oubliée avec les mots de
l'auteur. Le reste, c'est-à-dire penser en praticien, est le travail de la consigne chantiers.txt.
"""
from __future__ import annotations

from pathlib import Path
import re

from . import controle, gestes, optimizer
from .gestes import aplatir

_ICI = Path(__file__).parent
AJOUTS_MAX = 8

# ─── Quand cette voie s'ouvre ───────────────────────────────────────────────

_AUTRE_SUJET = re.compile(
    r"\b(?:autre (?:chose|sujet|point|truc)|deuxiemement|troisiemement|(?:deuxieme|second|troisieme|dernier|derniere) (?:chose|sujet|point|truc|projet|chantier)|"
    r"par ailleurs|rien a voir|en parallele|d'un autre cote|j'ai aussi|(?:il )?y a aussi|il faut aussi|il faudrait aussi|je voudrais aussi|je veux aussi|"
    r"plusieurs (?:choses|trucs|sujets|projets|points|chantiers))\b")
_SUJET = re.compile(
    r"(?:^|[.!?;:,\n]|\b(?:et|puis|alors|sinon|maintenant|apres|ensuite|aussi|enfin|bon|ah))\s*(?:pour|cote|concernant|quant a|au niveau d[eu]|sur|ensuite|d'abord)\s+"
    r"(?:(?:le|la|les|mon|ma|mes|notre|nos|un|une)\s+|l')([a-z]{4,})")
_TEMPS = {'semaine', 'moment', 'instant', 'suite', 'mois', 'journee', 'matin', 'soir', 'annee', 'fois', 'premiere', 'premier', 'reste', 'coup', 'place', 'base', 'plan'}
_CHERCHE = re.compile(
    r"\b(?:(?:une?|des|vraies?|d'autres|quelques|avoir|as|trouve\w*) (?:vraies? |bonnes? |nouvelles? )?idees?|j'ai (?:eu )?une idee|conseille[- ]moi|que (?:me )?conseilles?|"
    r"(?:je )?(?:ne )?sais pas (?:du tout |trop |vraiment |encore )?(?:si|comment|quoi|trop|par ou|quel\w*)|j'hesite|je me demande|comment (?:faire|on|je|tu)|"
    r"trouve[- ]moi (?:une?|des|comment)|trouv\w* comment|une (?:facon|maniere|solution)|ameliore\w*|pourquoi (?:ca|les|mon|ma|mes|on|personne)|"
    r"(?:ca|cela) (?:ne )?(?:marche|fonctionne|prend|donne|va) pas|que ferais[- ]tu|donne[- ]moi (?:ton avis|des pistes)|ton avis)\b")
_DEMANDE = re.compile(
    r"\b(?:je (?:veux|voudrais|souhaite)|j'aimerais|j'ai besoin|il (?:me )?(?:faut|faudrait)|faut que tu|tu (?:peux|pourrais|dois|vas)|que tu|peux-tu|est-ce que tu)\s+(?:pas\s+)?(?:que\s+)?(?:tu\s+)?([a-z'-]+(?:\s+[a-z'-]+)?)"
    r"|(?:^|[.!?;:,\n]|\b(?:et|puis|alors|ensuite|aussi|donc))\s*((?:fais|refais|prepare|trouve|cherche|compare|corrige|ecris|redige|organise|regarde|dis|donne|propose|cree|construis|"
    r"imagine|explique|range|trie|verifie|remplace|ajoute|retire|enleve|mets|sors|classe|reprends|analyse|calcule|traduis|resume|planifie|conseille)[a-z-]*\s+[a-z'-]+)")
_TRANSFORME = re.compile(r"\b(?:traduis|traduire|corrige (?:juste |seulement )?(?:les fautes|l'orthographe|ce|cette|le texte)|resume|reformule|recopie|mets (?:ce texte )?en forme|relis (?:ce|cette)|transcris)\b")
_TRANSMET = re.compile(r"\b(?:ecri\w*|redige\w*|repond\w*|prepare\w*)(?:[- ](?:lui|leur|moi|a|au|aux|un|une|le|la|mon|ma|petit|court))*\s+(?:[a-z]+\s+)?(?:message|mail|mel|sms|courrier|courriel|lettre|mot|texto)?\b")
_ECRIT = re.compile(r"\b(?:message|mail|sms|courrier|courriel|lettre|texto|ecri[sr]e?-(?:lui|leur)|reponds-(?:lui|leur)|ecri(?:s|re|ve|t) a)\b")


def _x(texte: str) -> str:
    return re.sub(r'[ \t]+', ' ', aplatir(texte)).strip()


def sujets(texte: str) -> int:
    """Combien de sujets la dictée annonce elle-même. Un ordre de grandeur, jamais montré au modèle."""
    x = _x(texte)
    noms = {m[1][:6] for m in _SUJET.finditer(x) if m[1] not in _TEMPS}
    return max(len(noms), 1 + len({m.group() for m in _AUTRE_SUJET.finditer(x)}))


def ouvert(texte: str) -> bool:
    """Au moins une partie laisse de la place à une idée, un choix ou une construction."""
    x = _x(texte)
    return bool(_CHERCHE.search(x) or any(re.search(m, x) for m in (optimizer._DECIDER, optimizer._CREER, optimizer._PROJET, optimizer._APPRENDRE)))


def concerne(texte: str) -> bool:
    x, mots = _x(texte), len(texte.split())
    if mots < 45 or _TRANSFORME.search(' '.join(x.split()[:25])) and sujets(texte) < 2:
        return False
    plusieurs = sujets(texte) > 1
    if _ECRIT.search(x) and _TRANSMET.search(x) and not plusieurs:
        return False                       # un seul message à transmettre : la méthode des messages est plus juste
    demandes = {(m[1] or m[2])[:14] for m in _DEMANDE.finditer(x)}
    if mots <= 100:
        return plusieurs and len(demandes) > 1 or mots >= 60 and bool(_CHERCHE.search(x))
    return len(demandes) > 1 or bool(demandes) and ouvert(texte) or bool(_CHERCHE.search(x))


def plafond(texte: str) -> int:
    """De la place pour un regard de métier par chantier, sans doubler la dictée."""
    mots = len(texte.split())
    return round((min(1.6 * mots, 1.1 * mots + 90) + 35 * min(max(sujets(texte), 1), 5)) / 10) * 10


# ─── Ce que le modèle reçoit ────────────────────────────────────────────────

def consigne(base: str, fil: bool, refaire: bool) -> str:
    """chantiers.txt, avec les passages utiles de Prompt Optimizer prélevés dans ses gabarits d'origine."""
    src = optimizer._sources()
    extraits = [optimizer._blocs(src['professional.ts.txt'], '- Detail mining:', '- Goal focusing:', '- Execution guidance:', '1. Maintain core intent:', '3. Avoid over-specification:'),
                optimizer._blocs(src['context-professional.ts.txt'], *(['- Extract domain terms'] if fil else []), '- Define scope/inputs/outputs'),
                optimizer._blocs(src['context-planning.ts.txt'], '- Clarify milestones'),
                optimizer._blocs(src['rewrite.ts.txt'], '2. Preserve ')]
    if refaire:
        extraits.append(optimizer._blocs(src['iterate.ts.txt'], '- Make precise modifications', '3. Appropriately integrate'))
    return base.strip().replace('[[OPTIMIZER]]', '\n'.join(extraits))


_PORTE = re.compile(r"\b(?:avant (?:que|qu'|de|d'|toute?|la|le|l'|mon|ma|son)|tant (?:que|qu')|une fois|apres (?:que|qu'|le|la|les|l'|son|sa|validation|accord)|"
                    r"des (?:que|qu')|seulement (?:si|quand|apres)|uniquement (?:si|quand|apres)|sauf si|a condition|sans (?:l'|mon |son )?accord|jusqu'a|d'abord|attend\w*|"
                    r"quand [^.,;]{1,40}\b(?:aura\w*|a|ont|sera|est)\b|si [^.,;]{2,60},|puis|ensuite|et apres)")
_TIENT = re.compile(r"\b(?:avant (?:que|qu'|de|d')|tant qu|(?<!moins )(?<!plus )une fois (?!par |sur |de |pour )|des qu|seulement (?:si|quand|apres)|uniquement (?:si|quand|apres)|a condition|sauf si|sans (?:l'|mon |son )?accord)"
                    r"|(?<!pas )(?<!demande )(?<!voir )(?<!savoir )(?<!moi )(?<!comme )(?<!meme )\bsi (?:j'|je |tu |il |elle |on |ils |elles |c'est |ca |y a |le |la |les |mon |ma |[a-z]+ (?:est|a|peut|veut|dit|prefere)\b)")
_CHARGE = re.compile(r"\bje (?:(?:ne |n'|le |la |les |l'|lui |leur |y |en |vous |te )*)[a-z]{2,}rai\b|\bj'[a-z]{2,}rai\b|\bje (?:m'en |m')(?:occupe|charge)\b|\bje me charge\b|\bje (?:gere|garde|reste|fournis|fournirai)\b|"
                     r"\bje (?:ne |n')?(?:veux|vais) (?:pas|plus|rien)\b|\bje refuse\b|\bc'est (?:moi|[a-z-]{3,}) qui\b|\bs'en occupe\b")
_NEGATIF = re.compile(r"\b(?:pas|jamais|rien|aucune?|sans|interdit\w*|hors de question|ni)\b")
_VEUT_PAS = re.compile(r"\b(?:surtout|n'|ne|sans|je veux pas|faut pas|pas de|pas d'|touche|interdit\w*|hors de question|aucune?)\b|\b(?:mets|fais|publie|envoie|change|invente|installe|supprime|utilise|prends|parle|appelle|contacte|achete|touche|tranche)s? (?:rien|pas|jamais)\b"
                       r"|\btu (?:la |le |les |l'|lui |leur )?[a-z]+ (?:pas|rien|jamais)\b")
_CORRIGE = re.compile(r"\b(?:enfin non|non pardon|pardon|plutot|je veux dire|finalement|oublie|attends|au temps pour moi|laisse tomber)\b|, non,")


def _phrases(texte: str, long: int = 32, court: int = 24) -> list[tuple[int, int]]:
    """Les passages entre deux ponctuations fortes ; un oral sans ponctuation se coupe à ses mots de liaison."""
    zones = []
    for m in re.finditer(r"(?:[^.!?;\n]|\.(?=\w))+", texte):
        if len(m.group().split()) <= long:
            zones.append(m.span())
            continue
        bornes = [m.start()] + [m.start() + b.end() for b in re.finditer(r",\s", m.group())] + [m.end()]
        if max(len(texte[a:b].split()) for a, b in zip(bornes, bornes[1:])) > long:
            plat = aplatir(m.group())
            bornes = sorted({*bornes, *(m.start() + b.start() for b in re.finditer(r"\b(?:mais|donc|et puis|du coup|par contre|et (?:je|tu|c'est|il faut))\b", plat))})
        debut = bornes[0]
        for i, b in enumerate(bornes[1:], 1):
            suivante = bornes[i + 1] if i + 1 < len(bornes) else None
            if suivante is None or len(texte[debut:suivante].split()) > court:
                zones.append((debut, b))
                debut = b
    return zones


def _net(passage: str) -> str:
    return re.sub(r'\s+', ' ', passage).strip(' ,;:.').replace('<', '‹').replace('>', '›')


# Deux indices indépendants disparus ensemble peuvent révéler un sujet entier oublié.
# Un seul nom, une heure isolée ou un nombre de version ne suffisent jamais.
_MESURE_SUJET = re.compile(r"(?<![\w.,])\d{1,6}\s?(?:h\b|heures?\b|minutes?\b|jours?\b|ans?\b|kg\b|euros?\b|€|%)", re.I)


def groupes_absents(original: str, sortie: str) -> list[str]:
    """Repères encore tous manquants d’un même paragraphe, après corrections parlées.

    La sortie vide sert à préparer le relevé pour la première demande. Ne jamais
    reconstruire le contenu avec ces indices, ni réinsérer une date périmée.
    """
    if len(original) > 16000 or '\n' not in original or not _MESURE_SUJET.search(original):
        return []
    t = controle._coller(original)
    paragraphes = [m for m in re.finditer(r'[^\n]+', t) if m.group().strip()]
    if len(paragraphes) < 2:
        return []
    resultat = []
    corriges = controle._corriges(t)
    absents = {v.casefold() for v in controle.disparus(t, sortie)}
    for bloc in paragraphes:
        ligne = bloc.group()
        if '⟦' in ligne or '<' in ligne or len(ligne.split()) < 6:
            continue
        mesures = [m.group().strip() for m in _MESURE_SUJET.finditer(ligne)
                   if bloc.start()+m.start() not in corriges]
        if not mesures or not all(v.casefold() in absents for v in mesures):
            continue
        noms = [m.group() for m in controle._NOM.finditer(ligne)
                if bloc.start()+m.start() not in corriges and not controle._DATE.fullmatch(m.group())]
        if noms and all(n.casefold() in absents for n in noms):
            resultat.append(' · '.join(list(dict.fromkeys(noms))[:4]+list(dict.fromkeys(mesures))[:4]))
    return list(dict.fromkeys(resultat))


# Une insatisfaction qui renvoie explicitement à un échange n’exprime pas à
# elle seule un accord ou une consigne d’installation. Le rédacteur ne consulte
# pas le dossier : c'est au destinataire de confronter la livraison à sa source.
_REFERENCE = re.compile(r"\b(?:(?:notre|cette|la derniere|l'ancienne) (?:discussion|conversation)|(?:notre|cet|le dernier) echange|nos (?:echanges|conversations)|on (?:s'etait dit|avait (?:convenu|decide|prevu|valide)))\b")
_ECART = re.compile(r"\b(?:ne correspond (?:pas|plus)|loin de ce que|m'attendais a (?:mieux|autre)|pas (?:exactement |du tout |vraiment )?(?:ce que|ce qu'on|comme|conforme|la meme|pareil)|pas ete respecte|tout autre chose)\b")
_ECARTE = re.compile(r"\b(?:oublie|ignore|ecarte|laisse tomber|ne (?:retourne|regarde|cherche|consulte|reprends|fouille|lis|relis) (?:surtout )?(?:pas|plus)|sans (?:lire|retourner|consulter|utiliser|chercher|relire)|pas (?:du tout )?(?:la |une )?priorite|plus (?:la |une )?priorite|secondaire|pour plus tard|traduis|reformule|resume|recopie|message a ecrire|ecris a|reponds a|reste sur ce texte)\b")


def ecart_a_retrouver(texte: str) -> bool:
    x=aplatir(texte)
    if _ECARTE.search(x) or any(t in x for t in ('«','»','"','```','⟦')):
        return False
    for passage in re.split(r'\n|\bautre chose(?=\s*[:,;])|[.!?]\s+autre chose\b|\b(?:par ailleurs|autre sujet|rien a voir)\b',x):
        if _ECART.search(passage) and _REFERENCE.search(passage):
            return True
    return False


def releve(texte: str, complet: bool = True) -> str:
    """Les passages exacts à ne pas perdre ni déformer. Vide si la dictée n'en contient pas.

    complet : faux sur les demandes courtes, où seuls les acteurs et l'ordre méritent d'être rappelés.
    """
    plat, zones = aplatir(texte), _phrases(texte, 20, 15)
    actes = [g for g in gestes.relever(texte) if g.sur and g.acteur not in ('toi', 'neutre')]
    acteurs, ordre, refus = [], [], []
    for a, b in zones:
        passage, p = _net(texte[a:b]), plat[a:b]
        if len(passage.split()) < 2 or '⟦' in passage or len(passage.split()) > 45:
            continue
        geste = any(a <= g.verbe[0] < b for g in actes)
        tenu = geste or complet and _CHARGE.search(p)
        if tenu:
            acteurs.append(passage)
        if _TIENT.search(p):
            if not tenu:
                ordre.append(passage)
        elif complet and not tenu and _NEGATIF.search(p) and _VEUT_PAS.search(p):
            refus.append(passage)
    corrections = []
    if complet:
        elements = {e[2]: e for e in controle._elements(texte)}
        for debut, neuf in controle._corriges(texte).items():
            vieux = elements[debut]
            corrections.append(f'{_net(texte[vieux[2]:vieux[3]])} est remplacé par {_net(texte[neuf[2]:neuf[3]])}')
    blocs = []
    if complet:
        groupes = groupes_absents(texte, '')
        if groupes:
            blocs.append('Repères de sujets distincts à garder avec leur raison d’être, même si le premier est un reproche et non un ordre :\n'
                         + '\n'.join('- ' + v for v in groupes[:8]))
        if ecart_a_retrouver(texte):
            blocs.append('Pour le seul résultat jugé décevant, demande au destinataire de remonter à la source de l’écart. '
                         'Fais-lui retrouver dans l’échange cité ce que j’ai demandé ou validé, distinct de ses propres idées. '
                         'Fais-lui montrer sur le même cas le passage que je reçois et la version concrète qui aurait servi mon but. '
                         'Adapte la preuve à cet objet. Si la trace manque, ne m’attribue pas un choix. Pas de modification en service déduite d’un reproche. '
                         'Évite de répéter ma déception ou d’expliquer que le résultat doit mieux correspondre à mes attentes.')
    for titre, liste, limite in (('Gestes et choix qui ne sont pas pour l’assistant (garde le même sujet, le même temps, la même condition) :', acteurs, 12),
                                 ('Ordre et conditions à garder collés à l’action :', ordre, 8), ('Refus et limites :', refus, 10),
                                 ('Corrections faites en parlant :', corrections, 8)):
        if liste:
            blocs.append(titre + '\n' + '\n'.join('- ' + p for p in list(dict.fromkeys(liste))[:limite]))
    return '\n'.join(blocs)


# ─── Ce que le code répare ou refuse après l'appel ──────────────────────────

def _racines(texte: str) -> set:
    return set(gestes._racines(aplatir(texte)))


def portes_perdues(original: str, texte: str) -> list[str]:
    """Phrases de la dictée où un geste qui engage dépend d'une condition, quand le texte garde le geste sans la condition."""
    plat, rendu = aplatir(original), aplatir(texte)
    zones, actes, faits = [(m.start(), m.end()) for m in re.finditer(r'[^.!?\n]+', rendu)], gestes.relever(original), gestes.relever(texte)
    perdues = []
    for a, b in _phrases(original):
        ici = [g for g in actes if a <= g.verbe[0] < b]
        if not ici or not _TIENT.search(plat[a:b]):
            continue
        for g in ici:
            memes = [f for f in faits if f.famille == g.famille and not (f.objets and g.objets and not f.objets & g.objets)]
            autour = [rendu[max(0, x - 1):y] for f in memes for x, y in zones if x <= f.verbe[0] < y]
            if memes and not any(f.nie for f in memes) and not any(_PORTE.search(z) for z in autour):
                perdues.append(_net(original[a:b]))
                break
    return list(dict.fromkeys(perdues))


# Un libellé positif explicitement rattaché à un objet ne se déduit pas de
# l’horaire de cet objet. Récupérer ses propres mots, jamais une variante.
_LIBELLE = re.compile(r"\b([\w-]{4,})\s+((?:en mode|au format|façon|sous le nom) ([A-ZÀ-Ý][\w-]{2,}))(?=(?: et tout)?[.!…]?(?:\s|$))")
_RETOUR = re.compile(r"\b(?:non|finalement|sinon|ou|plutot|oublie|jamais|sans|seulement si|si|sauf|surtout pas|abandonne|plus besoin|je change d'avis|remplace|je prefere|en fait|a la place|ne veux|je refuse|peut.etre|on verra)\b")


def intitules_perdus(original: str, texte: str):
    if len(original)>16000 or not _LIBELLE.search(original) or not ecart_a_retrouver(original):
        return []
    if re.search(r"\b(?:finalement|en fait|plutot|oublie|je prefere|je change d'avis|non(?=,)|je me corrige|remplace le mode)\b",aplatir(original)):
        return []
    a_restituer=[]
    for bloc in original.splitlines():
        trouves=list(_LIBELLE.finditer(bloc))
        if len(trouves)!=1 or _RETOUR.search(aplatir(bloc)) or _CORRIGE.search(aplatir(bloc)):
            continue
        m=trouves[0]
        if aplatir(m[3]) in aplatir(texte) or original.count(m[3])!=1:
            continue
        debut = re.split(r'[.!?…]',bloc[:m.start()])[-1].strip()
        if not re.match(r"(?:je (?:voulais|souhaitais|veux|voudrais)|j'avais demande|je m'attendais a|nous (?:voulions|souhaitions))\b",aplatir(debut)):
            continue
        if not re.match(r'(?: et tout)?(?:[.!…]|$)', bloc[m.end():]):
            continue
        mesures={v.group() for v in _MESURE_SUJET.finditer(bloc)}
        if len(mesures)==1:
            a_restituer.append((m[1],m[2],next(iter(mesures))))
    return a_restituer


def restituer_intitule(texte: str, original: str) -> str:
    for nom,libelle,mesure in intitules_perdus(original,texte):
        # Uniquement un titre court, isolé et univoque, sans phrase ni variante concurrente.
        lignes=texte.splitlines(keepends=True)
        indices=[i for i,t in enumerate(lignes) if (not i or not lignes[i-1].strip())
                 and len(t.split())<=9 and re.fullmatch(r"[\w \t'’\-À-ÿ]+",t.strip())
                 and re.search(r'\b'+re.escape(nom)+r'\b',t,re.I)
                 and t.strip().endswith(' '+mesure) and not _LIBELLE.search(t)]
        if len(indices)==1:
            i=indices[0];t=lignes[i];lignes[i]=t.rstrip()+' '+libelle+t[len(t.rstrip()):]
            texte=''.join(lignes)
    return texte


def rappeler(texte: str, original: str) -> str:
    """Une condition ou un refus que le modèle a laissé tomber revient avec les mots de l'auteur, en dernier paragraphe.

    Une phrase corrigée en route, trop longue ou qui contient un repère n'est pas recopiée : elle sera signalée.
    """
    texte = restituer_intitule(texte, original)
    phrases, manque = [_net(original[a:b]) for a, b in _phrases(original)], portes_perdues(original, texte)
    for extrait in controle.limites_perdues(original, texte):
        manque += [p for p in phrases if _net(extrait) in p][:1]
    remis = []
    for p in dict.fromkeys(manque):
        if len(p.split()) > 32 or '⟦' in p or '«' in p or _CORRIGE.search(aplatir(p)):
            continue
        p = re.sub(r"(?i)^(?:(?:et|ah|bon|euh|alors|donc|mais|puis|voilà|sinon|enfin)[\s,]+)+", '', p)
        # Une condition restituée ne doit pas suivre un ordre nu. Seul un
        # préfixe exact, en phrase autonome et finale, est remplaçable sans
        # déplacer une autre action. Sinon le contrôle de portée reste actif.
        prefixe = re.split(r"\s+(?=(?:seulement (?:quand|si|après)|si |après (?:mon|ma|la)|une fois |à condition ))",p,maxsplit=1,flags=re.I)
        if len(prefixe)==2:
            debut=prefixe[0].rstrip(' ,')
            end=re.search(r'(?:^|(?<=[.!?…])\s+|\n+)'+re.escape(debut)+r'[.!]\s*$',texte,re.I)
            if end and texte[:end.start()].count('«')==texte[:end.start()].count('»'):
                texte=texte[:end.start()]
        remis.append(p[:1].upper() + p[1:] + '.')
    return (texte.rstrip() + '\n\n' + ' '.join(remis)).strip() if remis else texte


_REPRISE = re.compile(r"(?<=[.!?…]) (?=(?:Pour (?:le|la|les|l['’]|mon|ma|mes|notre|nos)\b|Côté |Concernant |Quant (?:à|au)|Sur (?:le|la|les|l['’]|mon|ma|mes)\b|Au sujet d|En parallèle|Par ailleurs|"
                      r"(?:Premier|Deuxième|Troisième|Quatrième|Second|Dernier|Dernière) (?:chantier|sujet|point|projet|partie)|Dans l['’]ordre|\d[.)] ))")


def aerer(texte: str) -> str:
    """Un long bloc qui change de sujet reçoit ses lignes vides. Aucun mot ne bouge."""
    blocs = []
    for bloc in texte.split('\n\n'):
        if '\n' not in bloc and len(bloc.split()) > 90:
            morceaux = _REPRISE.split(bloc)
            sortie = [morceaux[0]]
            for m in morceaux[1:]:              # une phrase isolée ne fait pas un chantier
                if len(m.split()) >= 12 and len(sortie[-1].split()) >= 12:
                    sortie.append(m)
                else:
                    sortie[-1] += ' ' + m
            bloc = '\n\n'.join(sortie)
        blocs.append(bloc)
    return '\n\n'.join(blocs)


def plate(texte: str, original: str, ajouts) -> bool:
    """Une dictée ouverte seulement remise au propre : aucune idée signalée, presque aucun mot de fond nouveau."""
    if ajouts or not ouvert(original):
        return False
    pleins = [m[:5] for m in re.findall(r'[a-z]{5,}', aplatir(texte))]
    connus = {m[:5] for m in re.findall(r'[a-z]{4,}', aplatir(original))}
    return bool(pleins) and sum(m not in connus for m in pleins) < 0.2 * len(pleins)
