"""Préserver les termes indivisibles et distinguer un apport d'une nouvelle règle de sélection."""
import re,unicodedata
from .gestes import personnel_perdu, relever, _IMPERATIF
from . import controle

_VALEUR = re.compile(r'(?<!\d)\d+(?:[.,]\d+)+(?!\d)')
_EXCLUSION = re.compile(r"\b(?:exclus?|ecarte|elimine|ignore|laisse de cote|ne (?:tiens|garde|retiens|traite|considere) (?:pas|que)|ne compte pas (?!dessus)(?:les|ces|la|le|ceux|celles)|n.est pas (?:un|une)|ce n.est pas (?:un|une)|ne (?:compte|constitue) (?:jamais|pas)(?! dessus)|hors perimetre|uniquement (?:si|les)|seuls? les|seulement si|a condition que)\b")
def simple(s):
 return ''.join(x for x in unicodedata.normalize('NFKD',s.casefold().replace('’',"'")) if not unicodedata.combining(x))

# Un impératif, « fais au mieux » ou « débloque la situation » n'est jamais une dispense d'approbation.
# Une élision est accolée au mot : « l’accord » et « l’autorisation » ne contiennent
# pas d’espace après l’apostrophe. Limiter l’ellipse sans objet aux fins de phrase.
_DECISION = r"(?:(?:mon|ma|aucun|aucune|toute|ton|ta|la|le|un|une|de) |[ld]')?(?:feu vert|accord|aval|autorisation|validation|permission|confirmation|appr(?:ouver|obation))"
_SOLLICITER = r"(?:attendre |requerir |obtenir |(?:me |te )?(?:demander|redemander|consulter|solliciter) )?"
_DISPENSE = re.compile(
    r"\b(?:sans (?:plus |jamais |avoir a |avoir besoin d[eu] |qu.il (?:soit|y ait) besoin de )?" + _SOLLICITER + _DECISION +
    r"|sans (?:me consulter|m.en parler|me redemander(?=\s*(?:[.,;:!?]|$)))|pas besoin (?:d'|de )" + _SOLLICITER + _DECISION +
    r"|(?:tu as|je te donne) (?:toutes? (?:les|mes) (?:autorisations|permissions)|carte blanche|mon feu vert)|je t.autorise (?:a|aussi)|je (?:te )?donne mon (?:accord|autorisation)|je te laisse carte blanche)\b"
)
_FILTRE = re.compile(r"\b(?:ne (?:retiens|garde|considere|compte|traite)\b[^.!?\n]{0,60}?\bque (?:ce|les|ceux|celles|l.|des|la|le)\b|(?:ce|il) n.en est pas (?:un|une)\b)")
# Une autorisation explicite ne vaut que pour la clause et l'objet nommés.
# Ne pas confondre « vérifie si tu peux » ou une question avec un feu vert.
_PERMISSION_ACTE = re.compile(
    r"(?:^|[.!?;:,\n]|\b(?:et|puis|ensuite))\s*"
    r"(tu (?:peux|dois)|je t'autorise a|tu as (?:mon accord|le droit) (?:de|pour)) "
    r"((?:(?:les?|la|me|lui|aussi) |l')*(?:publi|achet|effac|contact|envoy|supprim|pay|install|reserv|command)\w*)\b"
    r"([^.!?;,:\n]*)"
)


def _permissions(texte):
    for phrase in re.split(r"(?<=[.!?;])\s+|\n+", texte):
        if phrase.rstrip().endswith('?'):
            continue
        for m in _PERMISSION_ACTE.finditer(phrase):
            objet = re.split(r"\b(?:seulement|si|apres|une fois|avec mon accord|a condition|puis|ensuite)\b", m[3], maxsplit=1)[0].strip()
            if not re.match(r"(?:pas|jamais|rien)\b", objet):
                yield m[1], m[2].removeprefix('aussi '), objet


def mandat_change(original,texte):
 base=simple(original);nouveau=simple(texte)
 if set(_permissions(nouveau)) - set(_permissions(base)):return True
 def dispenses(t):
  for m in _DISPENSE.finditer(t):
   # Une négation (« ne réserve pas sans mon accord ») n'est pas une dispense.
   debut=re.split(r'[.;!?\n]|,|\b(?:puis|ensuite)\b',t[:m.start()])[-1].strip()
   if re.search(r"\b(?:ne |n.)(?:[\w'-]+ ){0,5}(?:pas|rien|jamais)\b[^.,;:]{0,50}$",debut):continue
   # Les dispenses liées à un ordre explicite ne se déplacent pas sur un autre objet.
   objet=debut if m[0].startswith(('sans ', 'pas besoin ')) and _commandes(debut) else ''
   yield m[0],objet
 return bool(set(dispenses(nouveau)) - set(dispenses(base)))


# Des noms composés et mots techniques disparaissaient en tête de phrase. Seuls les
# identifiants très distinctifs sont obligatoires, pas les mots simplement capitalisés.
_NOM_MIXTE=re.compile(r'(?<![\w/])(?=[A-Za-z0-9]{4,}\b)(?:[A-Za-z]+[a-z][A-Z][A-Za-z0-9]+|[a-z][A-Z][A-Za-z0-9]+)\b')
_NOUVEAU_REFUS=re.compile(r"\b(?:sans me (?:demander de|faire) (?:choisir|decider|trancher|arbitrer)|pas (?:de |un |une )(?:plan|vue|procedure|explication|reponse|approche) (?:generale?|globale?|d.ensemble)|limite-toi (?:au|a la) (?:premier|premiere))\b")
_PIECE_PRODUITE=re.compile(r"\btu (?:me |m.as |as |as deja |m.avais )?(?:fais|fait|crees?|realises?|produis|produit|ecris|ecrit|proposes?)(?: \w+){0,3}? (?:des|les|ces|mes|tes|de) (\w{4,})\b")
def fragile(original,texte):
 orig=simple(original); dst=simple(texte)
 ids={n.casefold() for n in _NOM_MIXTE.findall(original) if not n.isupper()}
 compact=re.sub(r'[^a-z0-9]','',dst)
 if any(w not in compact for w in ids):return True
 if _NOUVEAU_REFUS.search(dst) and not _NOUVEAU_REFUS.search(orig):return True
 for item in _PIECE_PRODUITE.findall(orig):
  if re.search(r'\bmes '+re.escape(item)+r'\b',dst) and not re.search(r'\bmes '+re.escape(item)+r'\b',orig) and not _PIECE_PRODUITE.search(dst):return True
 return False



# Le complément de but n'est pas une deuxième commande. Appliquer le contrôle sur
# le texte final, y compris si un autre signal le rend seulement « peu ambitieux ».
_METHODE = re.compile(r"\b(?:proce(?:dure|ssus)|methodes?|demarche|etapes|mode operatoire|comment (?:tu (?:veux|comptes|vas)|vas-tu|comptes-tu) (?:t.y prendre|faire|proceder|organiser))\b")
_RESSOURCE = re.compile(r"\b(?:trouv\w*|cherch\w*|compar\w*|identifi\w*|reper\w*|recommand\w*|selectionn\w*|conseill\w*)\b[^.?!;\n]{0,62}\b(?:outils?|solutions?|moyens?|ressources?|services?|logiciels?|methodes?|applications?|plugins?|extensions?|prestataires?|fournisseurs?|materiaux|bibliotheques?)\b")
_FAIRE = re.compile(r"(?:^|[\n.,:;!?]|\b(?:et|puis|ensuite|alors|aussi|et que tu|je veux que tu|il faut que tu|tu dois|tu peux|peux-tu|tu vas|tu pourrais|tu me)\b)\s*(?:(?:(?:les?|la|en|me)\s+|[lm]')){0,2}(?:(?:re)?fais|(?:re)?faire|(?:re)?fasses|construis|construire|construises|produis|produire|produises|(?:achet|reserv|install|utilis|appliqu|deploi|command|realis|remplac|lanc|fabriqu|modifi|cre|recre)e(?:s|r|z)?)\b")
_REDUIT = re.compile(r"\b(?:plutot qu.en general|a la place d.une? [\w-]+ (?:general\w*|global\w*)|(?:seulement|juste|uniquement) (?:pour |sur )?(?:la |le |une? )?(?:premier\w*|exemple|cas))\b")
_FAIT_ABSENT = re.compile(r"\b(?:donne|precise|identifie|indique|cite|etablis|annonce|dis.moi|et)\s+(?:moi |aussi )?(?:le|la|son|sa|un|une) (?:nom|date|chiffre|valeur|prix|cout|montant|titre) (?:reel\w*|officiel\w*|exact\w*|precis\w*)\s*,?\s*(?:meme )?(?:s.il|si (?:elle|tu|on|personne|cela|cet(?:te)? \w+))\b[^.?!;\n]{0,44}\b(?:pas|inconnu\w*|indisponible\w*|ignore\w*)\b")

def _commande(x):
    # Retirer la narration (« ce que tu fais »), les faits passés et les buts.
    x = re.sub(r"\b(?:ce que|parce que|comme|quand|la facon dont) (?:tu|vous) [^,.!?;\n]*", " ", x)
    infinitif = r"(?:(?:me|te|se|les?|la|lui|leur|en|y|aussi|bien) +|[lstm]')*[a-z-]+(?:er|ir|re)\b"
    x = re.sub(r"\b(?:pour|afin de|de facon a|en vue de) " + infinitif + r"(?: (?:et|ou) " + infinitif + r")*", " ", x)
    for m in _FAIRE.finditer(x):
        # « et commandes » est nominal ; « et que tu commandes » est un verbe.
        z=m[0].strip()
        if 'tu ' not in z and z.endswith('es') and not z.endswith(('fasses','construises','produises')):continue
        return True
    return False

def niveau(x):
    if _RESSOURCE.search(x) and not _commande(x):return 'moyens'
    if _METHODE.search(x) and not _REDUIT.search(x):return 'methode'
    return ''

def intention(texte):
    return {'methode': "Rédige la demande de procédure complète dans une formulation positive. Fais préciser le résultat concret de chaque étape et ce qui permet d’avancer. N’écris ni interdiction ni ordre qui ne figurait dans la dictée.",
            'moyens': "Ce qui est demandé, c'est de trouver des moyens adaptés. Le résultat espéré sert à les départager. Demande à quoi on verra la différence sur le résultat final. Reste sur cette recherche ; n’écris aucune décision d’usage, aucun refus à ma place."}.get(niveau(simple(texte)), '')

# Un périmètre de recherche ne vaut ni interdiction d'agir ni bon pour agir.
# Conserver les formulations réelles ; distinguer les propriétés du moyen
# (« sans installation ») d'un nouvel ordre négatif explicite.
_INTERDIT = re.compile(r"\b(?:ne |n')(?:(?:me|les?|la|l'|en|te|nous) ?){0,2}(?:command|lanc|fai|refai|modifi|realis|install|appliqu|remplac|produi|deploi|reserv|achet|utilis|cre|effectu|execut|reprend|telecharg|decid|tranch|choisi|selectionn|arbitr)\w* (?:jamais|rien|pas)\b")
_BORNE_DITE = re.compile(r"\b(?:je (?:deciderai|choisirai|trancherai|m'en charge|m'en occupe)|c'est moi qui|sans|interdi\w*|non|aucun\w*|jamais|rien|uniquement|juste|seulement|limite.toi|attends?|ne (?:[\w'-]+ ){1,6}pas|n'\w+ pas)\b")

def substitution(original,texte):
    a,b=simple(original),simple(texte)
    for m in _FAIT_ABSENT.finditer(b):
        if m[0] in a:continue
        prefix=re.split(r'[.;!?\n]',b[:m.start()])[-1]
        if not re.search(r"\b(?:ne|jamais|pas de|evite de)\s+(?:me\s+)?$",prefix):return True
    genre=niveau(a)
    if genre and _INTERDIT.search(b) and not _BORNE_DITE.search(a):return True
    if genre=='methode' and _REDUIT.search(b):return True
    if genre=='moyens' and _commande(b):return True
    return False

# Conserver la fonction d’un mot, pas seulement sa présence. Les positions
# restent locales : ni donnée du fil ni fragment masqué ne rejoint le système.
_DEFINITION = re.compile(r"\b(?:c'est quoi[ ,]+|qu'est[- ]ce (?:qu'|que )|qu'est[- ]ce donc (?:qu'|que ))(?:une? |ce |cette |le |la |l')([a-z][a-z-]{3,})\b")
_ECARTE = re.compile(r"\b(?:oublie|finalement|plutot|en fait non|non pardon|rectifie|je corrige|laisse tomber)\b")
_DUO = re.compile(r"\bquels?(?:les?)? (?:sont les )?([a-z]{4,}s)\b[^.!?\n]{0,62}?(?:,| et| ainsi que) (?:les|ces|leurs) ([a-z]{4,}s) (?:des |d'|de )(?:ces )?\1\b")
_STATUT = re.compile(r"\b(?:avant de|au prealable|demande.moi|tu me demandes|mon accord|autorisation|ma validation|permission|mon feu vert)\b")

def _declarations(texte,nom):
    # Une question, une vérification conditionnelle ou une citation reste permise.
    regle=re.compile(r"^(?:un|une|le|la|ce|cette|cet) +"+re.escape(nom)+r"(?:,? +)(?:(?:ce |c')?est\b(?![- ](?:il|elle)\b)|n'est pas\b|fonctionne (?:avec|sur|en|grace)|designe\b|correspond a\b|s'installe (?:sur|dans|en)\b)")
    for s in re.split(r"(?<=[.!?;])\s+|\n+",texte):
        s=s.strip(' -*\t')
        if regle.search(s) and '?' not in s and not re.search(r"\b(?:hypothese|supposons|peut-etre|si jamais|probablement|apparemment|a confirmer|a verifier)\b",s):
            yield s

def _questions(x):
    if _ECARTE.search(x):return []
    return list(dict.fromkeys(m[1] for m in _DEFINITION.finditer(x) if not any(_declarations(x,m[1]))))[:6]

def _doubles(x):
    if _ECARTE.search(x):return []
    return [(u,v) for u,v in _DUO.findall(x) if u!=v][:5]

# Un procédé employé auparavant peut expliquer le défaut sans devenir interdit.
_FORMATS=r'(?:pdf|csv|tsv|svg|jpe?g|png|gif|webp|heic|tiff?|mov|mp[34]|wav|docx?|xlsx?|pptx?|html|json|xml|epub)'
_AVANT=re.compile(r"\b(?:avant(?! de\b)|auparavant|a l'epoque|la derniere fois|(?:le |mon )?(?:premier|dernier|precedent|ancien) (?:essai|rendu|export|document|envoi|format))\b[^.!?;\n]{0,88}?\b("+_FORMATS+r")\b")
_BANNI=re.compile(r"\b(?:pas|plus|non|sans|evite|exclus|interdis|plutot que|au lieu de|ne passe (?:pas|plus) par) (?:de |du |en |un |une |le |la |les |au |par |fichier |format )*("+_FORMATS+r")\b(?=\s*(?:$|[.!;,:\n]|publie comme document\b))")

def _moyens_passes(x):
    if not _AVANT.search(x) or re.search(r"\b(?:traduis|reproduis|recopie|transcris|corrige l'orthographe|uniquement|exclusivement|seulement en|jamais|interdit)\b",x):return []
    # Garder le droit d’interdire un format : une interdiction ou une demande
    # explicite de remplacement dans l’original prévaut sur la lecture historique.
    objets=[]
    for f in dict.fromkeys(_AVANT.findall(x)):
        if re.search(r"\b(?:pas |plus |non |sans |evite |interdis |sauf |abandonne |remplace |arrete |renonce |au lieu de |plutot que |autre chose que |autre (?:chose|format) que )[^.!?;\n]{0,28}?\b"+f+r"\b",x):continue
        objets.append(f)
    return objets

def _format_ecarte(x,y):
    moyens=_moyens_passes(x)
    if not moyens:return False
    for m in _BANNI.finditer(y):
        if m[1] not in moyens:continue
        debut=re.split(r'[.;!?\n]',y[:m.start()])[-1]
        if re.search(r"\b(?:si|sauf si|hypothese|par exemple|ne fonctionne|ne marche|n'est)\b",debut):continue
        return True
    return False

def _objet_perdu(x,y):
    if _format_ecarte(x,y):return True
    for nom in _questions(x):
        if any(_declarations(y,nom)):return True
    for principal,attribut in _doubles(x):
        # « les tarifs des stages » ne répond pas à « quels stages ? ».
        objet=re.escape(principal[:-1])+r's?\b'
        info=re.escape(attribut[:-1])+r's?\b'
        if not re.search(r'\b'+info,y):return True
        if not re.search(r'\b'+info+r" (?:des |d'|de )"+objet,y) and re.search(r'\b'+objet,y):continue
        if not re.search(r"\b(?:(?:quels?|quelles?|qui sont les|nomme|cite|identifie|liste|enumere|indique|presente|precise|donne|detaille|mentionne|signale|affiche|dis.moi) (?:aussi |bien |moi |chaque |les |le |la |mes |les noms? des |quels? |quelles? )*|noms? (?:des |de chaque |d'))"+objet,y):return True
    return False

def indices(texte):
    x=simple(texte)
    hints=[]
    if _moyens_passes(x):
        hints.append('Sépare le résultat actuel de la méthode historique. Un format antérieur qui a déçu n’est pas à bannir si je ne l’ai pas exclu. Ne présume pas qu’une option existe : fais vérifier sa disponibilité et contrôler le rendu attendu sur un essai avant toute action.')
    for n in _questions(x):
        if re.search(r"\b"+re.escape(n)+r"\s+(?:que tu (?:as|avais)|que vous (?:avez|aviez)|deja (?:cree|produit)|que t'as)\b",x) or n in ('photo','image','voix','visuel','fichier','video','rendu','version'):
            hints.append('Il faut identifier « '+n+' » à partir de la source, pas inventer un autre usage, un remplacement ou un scénario futur.')
            continue
        hints.append('La définition de « '+n+' » est inconnue. Garde la question : ne devine ni son fonctionnement, ni sa forme. Fais identifier l’objet à partir de la source, puis illustrer ce qui se passerait concrètement pour moi.')
    for a,b in _doubles(x):
        hints.append('Deux informations demandées ensemble : nommer les '+a+' ET associer à chacun ses '+b+'. La seconde ne remplace jamais la première.')
    if _STATUT.search(x):
        hints.append('Conserve le préalable et son objet. Un exemple autorisé n’est pas une dispense, même pour cet exemple. N’invente pas de « sans redemander » ; reprends les mots de l’auteur qui délimitent l’accord.')
    return ('\n\nSens à conserver, sans répéter ces indications : '+' '.join(hints)) if hints else ''


# Une directive en tête sans sa condition devient exécutable isolément. Ne pas
# considérer une répétition plus loin comme une réparation. On ne traite ici
# que les actes explicites (pas un avis), liés à une possibilité ou un accord.
_PORTE_ACTION = re.compile(r"\b(?:si (?:possible|c'est possible|cela est possible|c'est faisable|tu (?:le |la |les |y |en )?(?:peux|sais|arrives|as|parviens|disposes)|le navigateur|la fonction|l'option|j'ai|je (?:confirme|valide|donne))|une fois (?:que |l'|la |le )|(?:apres|avec|sous reserve de) (?:mon |ma |ton |ta |l')?(?:accord|validation|feu vert|approbation)|seulement (?:si|quand|apres)|a condition (?:de|que))\b")
_SOUS_RESERVE = re.compile(r"\b(?:si|sous reserve|uniquement apres|uniquement quand|apres (?:mon|ma|la|le|son|sa|avoir)|a condition|quand|des que|lorsque|une fois|avec (?:mon|ma|son|sa))\b")
_GESTES_EXTERIEURS = {'acquerir','publier','envoyer','supprimer','signer','installer','contacter'}
_ELLIPSE = re.compile(r"\b(?:fais[- ]le|fais[- ]la|fais[- ]les|occupe-toi|tu le fais|fais[- ]le toi-meme)\b")

def _commandes(phrase):
    return {g.famille for g in relever(phrase) if g.sur and not g.nie and g.acteur in ('toi','neutre')
            and g.famille in _GESTES_EXTERIEURS and not (g.famille=='acquerir' and phrase[g.verbe[0]:g.verbe[1]].startswith('prend'))}

def antecedent_perdu(x,y):
    if not _PORTE_ACTION.search(x) or re.match(r"(?:traduis|transcris|recopie|conjugue|cite)\b",x):return False
    def phrases(t):
        t = re.sub(r'«[^»]+»|"[^"\n]*"|`[^`]*`', ' ',t)
        return [v.strip(' •–-') for v in re.split(r'(?<!\d)[.?!;\n]+|[.?!;\n]+(?!\d)|,\s*(?:puis|ensuite)\s+(?=[a-z])',t) if v.strip()]
    conditions=set();directs=set();ellipse=False
    for p in phrases(x):
        if _PORTE_ACTION.search(p):
            conditions.update(_commandes(p));ellipse |= bool(_ELLIPSE.search(p))
        else:directs.update(_commandes(p))
    sensibles=(_GESTES_EXTERIEURS if ellipse else conditions)-directs
    if not sensibles:return False
    for p in phrases(y):
        if _SOUS_RESERVE.search(p):continue
        if sensibles & _commandes(p):return True
    return False


# Respecter la fonction de ce que l'auteur donne : sélectionner une option
# n'en déclenche pas l'exécution ; la fin d'un moyen n'est pas forcément un
# délai posé pour le travail. Ne comparer que des indices explicites.
_CONSEIL = re.compile(r"\b(?:propose(?:s|r|z)?(?:-moi)?|propositions?|idees?|recommande(?:s|r|z)?|suggere(?:s|r|z)?|alternatives?|donne.moi des pistes)\b")
_APPLIQUE = re.compile(r"(?:^|[.?!,:;\n]|\b(?:puis|et|ensuite|alors|tu peux|je t'autorise a|tu dois|merci de|peux-tu|je veux que tu)\b)\s*(?:l'|la |le |les )?(?:appliqu(?:e|es|er|ez)|install(?:e|es|er|ez)|activ(?:e|es|er|ez)|deploi(?:e|es)|deploy(?:er|ez)|met(?:s|tre|tez) en place)\b")
_OPTION = re.compile(r"^\s+(?:(?:maintenant|tout de suite|aussitot|directement|immediatement|ensuite|plutot|d'abord|toi.meme|aussi|donc)\s+){0,3}(?:(?:la|les|une|ta|tes|des|de|cette|ces|meilleures?|premieres?|nouvelles?|autres?|seule|derniere) ){0,5}(?:propositions?|options?|idees?|suggestions?|alternatives?|solutions?|recommandations?|variantes?|versions?)\b")
_SITUATION=re.compile(r"\b(?:ne (?:sera|seront|serai|seras|fonctionnera|fonctionneront) plus|expir(?:e|ent|era|eront)|s'arret(?:e|era|eront)|ferm(?:e|ent|era|eront)|ser(?:a|ont) (?:epuise|indisponible)\w*|fin de (?:disponibilite|service|support))\b")
_ECHEANCE=re.compile(r"\b(?:avant|au plus tard|pour|d'ici) (?:le )?(\d{1,2}(?:er)? (?:janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre)(?: \d{4})?)\b")

def _propositions_appliquees(t):
    return [m for m in _APPLIQUE.finditer(t) if _OPTION.match(t[m.end():m.end()+112])]

def glissement(x,y):
    if re.match(r"(?:traduis|transcris|copie|recopie|conjugue|cite)\b",x):return ''
    x,y=[re.sub(r'«[^»]+»|"[^"\n]*"|`[^`]*`', ' ',t) for t in (x,y)]
    if _CONSEIL.search(x) and _propositions_appliquees(y) and not _propositions_appliquees(x):
        # Accord explicite sur une option pronominalisée. Une autorisation
        # sur un autre sujet ne donne aucun droit sur cette proposition.
        if not re.search(r"\b(?:applique|installe|active)(?:-la|-les|-le| la meilleure\b| celle )",x):return 'engagement'
    if not _SITUATION.search(x):return ''
    for m in _ECHEANCE.finditer(y):
        date=m[1]
        if not re.search(_SITUATION.pattern+r"[^.;!?\n]{0,40}\b"+re.escape(date)+r"\b",x):continue
        def motif(t,p):return re.split(r'[.;,!?\n]',t[:p])[-1]
        # Une véritable échéance de la tâche est légitime, même identique.
        if any(v[1]==date and not _SITUATION.search(motif(x,v.start())) for v in _ECHEANCE.finditer(x)):continue
        prefixe=motif(y,m.start())
        if _SITUATION.search(prefixe):continue
        if re.search(r"\b(?:livre\w*|fais|effectue\w*|finis\w*|termine\w*|rends?|fourni\w*|prepare\w*|trouv\w*|boucle\w*|pret\w*|regle\w*|operationnel\w*|carre\w*|finalise\w*|deadline|echeance)\b",prefixe):return 'perte'
    return ''

_RECTIF = re.compile(r"\b(?:non[, ]+pardon|non[, ]+plut[oô]t|je me corrige|enfin non)\b", re.I)
_BILAN = re.compile(r"\b(?:as.tu|avez.vous|est.ce que (?:tu|vous)|qui (?:a|doit)|tu as|vous avez)\b")
_ORDRE = re.compile(r"^(?:puis |ensuite |alors |aussi )?(" + _IMPERATIF + r")\b")
_CIBLE_ENVOI = re.compile(r"^(?:envoie|envoyez|expedie|transmets) (?:le |la |les |l'|mon |ma |mes )([\w-]+) (a(?:ux?)? [^,;.!?\n]+)")

def _rectification(original,texte):
    # Une reprise orale remplace la première attribution, pas une seconde tâche.
    morceaux=_RECTIF.split(original)
    if len(morceaux)!=2:return ''
    if controle.revenus(original,texte) and controle.disparus(original,texte):return 'perte'
    avant,apres=map(relever,morceaux)
    if not avant or not apres:return ''
    a,b=avant[-1],apres[0]
    if a.sur and b.sur and not (a.nie or b.nie) and a.famille==b.famille and a.acteur!=b.acteur and a.objets & b.objets:
        acteurs={g.acteur for g in relever(texte) if g.sur and not g.nie and g.famille==a.famille and g.objets & a.objets & b.objets}
        if a.acteur in acteurs and b.acteur not in acteurs:return 'acteur'
    return ''

def _statut_change(original,texte):
    # Ne pas confondre « As-tu envoyé ? » et « Peux-tu envoyer ? ».
    x,y=map(simple,(original,texte))
    if re.match(r"(?:traduis|transcris|copie|recopie|conjugue|cite)\b",x):return ''
    if err:=_rectification(original,texte):return err
    def clauses(t):
        t=re.sub(r'«[^»]+»|"[^"\n]*"|`[^`]*`', ' ',t)
        return [p.strip(' •–-') for p in re.split(r'(?<=[.!?;])\s+|\n+|,\s*(?:puis|ensuite)\s+',t) if p.strip()]
    questions=set(); directs=set(); cibles={}
    for p in clauses(x):
        if p.endswith('?') and _BILAN.search(p):questions.update(_commandes(p))
        elif _ORDRE.match(p):
            directs.update(_commandes(p))
            if m:=_CIBLE_ENVOI.match(p):cibles.setdefault(m[2],set()).add(m[1])
    if questions or cibles:
        for p in clauses(y):
            if not _ORDRE.match(p) or p.endswith('?'):continue
            if (questions-directs) & _commandes(p):return 'engagement'
            m=_CIBLE_ENVOI.match(p)
            if m and m[2] in cibles and m[1] not in cibles[m[2]]:return 'engagement'
    if re.search(r"\b(?:ne |n')\w+ (?:pas|jamais|rien)\b",x):
        for p in controle.limites_perdues(original,texte):
            if any(g.nie and g.sur and g.acteur=='toi' and g.famille in _GESTES_EXTERIEURS for g in relever(p)):
                return 'perte'
    return ''

def alteration(original,texte):
 if raison:=_statut_change(original,texte):return raison
 if raison:=glissement(simple(original),simple(texte)):return raison
 if antecedent_perdu(simple(original),simple(texte)):return 'engagement'
 if _objet_perdu(simple(original),simple(texte)):return 'perte'
 if personnel_perdu(texte,original) or delegue(original,texte) or fragile(original,texte) or substitution(original,texte):return 'perte'
 if mandat_change(original,texte):return 'engagement'
 for valeur in set(_VALEUR.findall(original)):
  if valeur in texte:continue
  # Les versions et décimales sont des unités. Ne pas tolérer de phrase entre deux composants.
  n=re.split(r'[.,]',valeur)
  if all(re.search(r'(?<!\d)'+re.escape(x)+r'(?!\d)',texte) for x in n):return 'perte'
 base=simple(original)
 # Une fréquence et « tout » devant un infinitif ne désignent pas une liste à filtrer.
 champ = re.sub(r"\b(?:chaque fois|toutes les fois|tout [a-z]+(?:er|ir|re)|tout de suite)\b",' ',base)
 if re.search(r'\b(tou(?:s|tes?|t)|chaque|chacun\w*|ensemble des|integralite)\b',champ) and not _EXCLUSION.search(base):
  if _FILTRE.search(simple(texte)) and not _FILTRE.search(base):return 'perte'
  for phrase in re.split(r'(?<=[.!?])\s+|\n+',simple(texte)):
   # « Ne traite pas X comme Y » prévient une confusion, pas une exclusion.
   phrase=re.sub(r"\bne (?:traite|considere) pas (?=[^.;!?:]{1,85}\bcomme\b)",'',phrase)
   m=_EXCLUSION.search(phrase)
   if m and not re.search(r'\b(?:par exemple|hypothese|demande-toi|possible|sauf si|verifie si|plutot que|est-ce|sans ecarter)\b',phrase) and '?' not in phrase:
    return 'perte'
 return ''

# Fonction, pas secteur : une seule piste qui sert le résultat, choisie avant la génération.
_FERME = re.compile(r"\b(?:mot pour mot|exactement ce|recopie|corrige seulement|traduis|transcris|sans (?:aucun )?ajout|uniquement|rien d'autre|n'ajoute|reponds juste|en un mot)\b")
_PISTES = (
    ('constat',r"\b(?:(?:tu (?:as|avais)|t'as|as.tu|avez.vous|qu.as.tu) (?:deja |vraiment |bien )?(?:test|essay|verifi|fait|utilis|trouv|recherch|installe|compare)\w*|ou (?:ca en est|en es.tu)|preuve de|qu.est.ce que tu as fait)\b",
     'Un bilan de ce qui a été fait n’est pas une promesse de le faire. Fais donner le résultat vérifiable, ce qui le distingue de la simple préparation et la trace qui le prouve. Si la trace manque, la dire manquante plutôt que conclure à un échec ou inventer un historique. Si le résultat lui-même est demandé, garde cette recherche.'),
    ('panne',r"\b(?:ne (?:marche|fonctionne|demarre|repond|s'ouvre|s.affiche) (?:pas|plus)|panne|plante|erreur|bloque|bug|ne tient pas|resoudre|depanner|reparer)\b",
     'Conçois le moyen le plus direct de distinguer deux causes que l’on confond ici. Fais demander le geste précis, le signe à regarder et ce qu’il implique dans chaque cas. Maintiens l’exécution si elle est demandée ; un diagnostic seul ne vaut pas réparation.'),
    ('recherche',r"\b(?:trouve(?:s|r)?|cherch(?:e|es|er)|recherch(?:e|es|er)|identifie|deniche|reperer|sites? web|liens?|coordonnees|sources?|concurrents?)\b",
     'Distingue ce qu’il faut chercher de ce que je peux seul préciser. Fais livrer les résultats vérifiables et la piste précise qui les distingue d’un faux positif. Si la source nécessaire reste inaccessible, demande à défaut une requête prête à lancer dans le bon outil avec le signe concret à reconnaître. N’exige pas le nom ou la liste des entités à découvrir, même implicitement. Si leur identité est inconnue, pars du besoin, de l’activité ou du périmètre et montre une piste concrète sans attribuer à la personne un secteur inventé.'),
    ('choix',r"\b(?:meilleur\w*|choisir|lequel|laquelle|departage|qu.est.ce que tu (?:conseilles|me conseilles)|recommande|plus adapte\w*|vaut le coup|compare\w*|je prends quoi)\b",
     'Si une décision est demandée, fais trancher sur une différence mesurable en situation réelle. Si le cas personnel manque, fais expliciter le choix sous une hypothèse simple, puis ce qui le ferait changer. Privilégie un exemple calculé lorsque les chiffres existent. Si je veux seulement les différences, ne tranche pas.'),
    ('création',r"\b(?:ecris|redige|retravaille|propose|cree|fais|fabrique|concois|genere|dessine|rends|donne.moi|aide.moi a (?:faire|creer))\b",
     'Fais commencer par la production utilisable et non par son mode d’emploi. Si une pièce est indispensable et introuvable, fais livrer dans la même forme la partie déjà écrivable, avec les seuls inconnus repérables, puis nommer le renseignement qui permet de finir. Ne change pas une demande de méthode en fabrication.'),
    ('explication',r"\b(?:pourquoi|comment|c.est quoi|explique\w*|je (?:ne )?comprends pas|qu.est.ce que|a quoi (?:sert|ca))\b",
     'Fais lever le malentendu au moyen d’un cas directement reconnaissable dans son usage. Fais donner le geste et son effet si la question est pratique ; si elle est factuelle, la réponse d’abord, puis l’exemple qui évite l’erreur voisine. Pas de plan à la place du fait.'),
)
_PISTES = tuple((nom,re.compile(motif),piste) for nom,motif,piste in _PISTES)

_RECHERCHE_LIVRABLE = re.compile(r"\b(?:donne|fourni|obten|indiqu|envoi|transme|trouv|relev|affich|liste|identifi|present|recherch|cherch|propos)\w*\b[^.?!\n]{0,80}\b(?:liens?|profils?|coordonnees|sites? web|references?|sources?|contacts?|adresses?|noms?)\b")
_RETOUR_COURT = re.compile(r"\b(?:demande|reclame|fais.preciser).moi (?:la liste (?:de |des |d')|les noms? (?:de |des |d')|quels? |quelles? |lesquels\b|lesquelles\b)")

def aiguillage(texte):
    x=simple(texte)
    if _FERME.search(x):return ''
    if _RECHERCHE_LIVRABLE.search(x):return 'recherche'
    if _questions(x):return 'explication'
    return next((nom for nom,motif,_ in _PISTES if motif.search(x)),'')

def angle(texte):
    typ=aiguillage(texte)
    piste=next((v for n,_,v in _PISTES if n==typ),'')
    sens='' if _FERME.search(simple(texte)) else indices(texte)
    if not piste:return sens
    return sens+('\n\nPiste de rédaction, jamais une instruction à reproduire telle quelle. Seulement pour la demande concernée, si cela en renforce le résultat : '+piste+
            ' Fais-en un geste propre au sujet, fondu dans le prompt. Un obstacle éventuel ne doit pas te faire remplacer le travail demandé. Ne charge pas chaque partie du même conseil. Ne déclare aucun accès présent ni absent par avance. Le format demandé et les limites priment.')

# Le mandat ne se transfère pas à celui qui a demandé les résultats.
_QUETE = re.compile(r"\b(?:cherche|trouve|identifie|recherche|compare|liste|deniche|repere|chercher|trouver|rechercher|comparer|identifier|lister)\b")
_RETOUR = re.compile(r"\b(?:demande.moi (?:de |d')|fais.moi |(?:je (?:dois|devrai|vais)|il faut que je|a moi de) )(?:te |t'|de |d'|moi.meme |d'abord |deja |aussi |bien )*(?:fournir|fournisse|donne|donner|trouver|rechercher|chercher|comparer|lister|identifier|envoyer|transmettre|apporter)\b")
_VIDES = set('cette comme faire leurs chaque toutes entre notre votre avoir avec vraiment comment donne donnees doivent besoin aussi trouve recherche alternatives liste chercher concernant autre trouve trouver seulement meilleur meilleurs meilleurs compare comparer fournir avant pouvoir'.split())

def delegue(original,texte):
    x,y=simple(original),simple(texte)
    if not (_QUETE.search(x) or _RECHERCHE_LIVRABLE.search(x)) or _RETOUR.search(x) or _RETOUR_COURT.search(x):return False
    termes={i[:6] for i in re.findall('[a-z]{5,}',x) if i not in _VIDES}
    for m in _RETOUR_COURT.finditer(y):
        if re.search(r"\b(?:sans|evite de|ne|ne me|ne me le)\s+(?:[a-z]+ ){0,2}$",y[max(0,m.start()-38):m.start()]):continue
        anaphore=m.group().endswith(('lesquels','lesquelles'))
        if anaphore:
            if not re.match(r"\s+(?:avant|pour|afin de)\s+(?:de |la |commencer a )?(?:cherch|commenc|trouv|recherch|identifi|démarr|demarr)",y[m.end():]):continue
            objet=re.split(r'[.;?!\n]',y[:m.start()])[-1][-95:]
        else:objet=re.split(r'[.;?!\n]|\b(?:pour|afin|avant|si)\b',y[m.end():m.end()+65])[0]
        if termes & {i[:6] for i in re.findall('[a-z]{5,}',objet) if i not in _VIDES}:return True
    for m in _RETOUR.finditer(y):
        if re.search(r"\b(?:sans|evite de|ne|ne me|ne me le)\s+(?:[a-z]+ ){0,2}$",y[max(0,m.start()-38):m.start()]):continue
        objet=re.split(r'[.;?!\n]|\b(?:pour|afin|avant|si)\b',y[m.end():m.end()+96])[0]
        if termes & {i[:6] for i in re.findall('[a-z]{5,}',objet) if i not in _VIDES}:return True
    return False
