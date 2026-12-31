"""Repères de métier pour les demandes ouvertes, à la place d'`optimizer._ANGLES`.

Un profil (les sept d'`optimizer.profil`) donne une base ; le support nommé dans la
dictée (podcast, écran, langue, panne…) précise le geste, le résultat et le contrôle.
Un seul support par demande. En cas d'hésitation, aucun : la base suffit, et la recette
d'un métier ne passe pas dans un autre.

Chaque phrase s'adresse à l'assistant destinataire (« tu »), « je » étant l'auteur : si
le rédacteur en reprend une, elle reste dans la bonne voix. Aucun nombre, aucun droit
d'agir au-dehors, aucun moyen supposé. Module autonome : ni réseau, ni fichier, ni modèle.
"""
from __future__ import annotations

import re
import unicodedata

PROFILS = ('production', 'activite', 'choix', 'apprentissage', 'diagnostic', 'creation', 'projet')
CHAMPS = ('metier', 'geste', 'livre', 'controle')

# Ce que chaque champ met en œuvre dans les cinq sources déjà fusionnées (citations exactes).
APPUIS = {
    'metier': ('hermes-enhance-prompt', 'What a top professional in this field would do here that the user did not ask for.'),
    'geste': ('be-ambitious', 'Do what the expert does, not how they talk.'),
    'matiere': ('hermes-enhance-prompt', 'The rawest material they would start from instead of a summary'),
    'livre': ('be-ambitious', 'Replace the nouns with verbs.'),
    'controle': ('be-ambitious', 'An outside judge decides if it worked.'),
    'limites': ('prompt-master', 'What MUST and MUST NOT happen, scope boundaries'),
    'faits': ('master-prompt-mod', 'never invent a fact, file, tool or result'),
    'portee': ('prompt-optimizer', '3. Avoid over-specification:'),
}

ENTETE = ("Repère de métier, à transformer. Chaque phrase que tu en gardes doit nommer un élément de ma demande ; "
          "celle qui n'y trouve pas d'appui disparaît. Mes choix, mes limites et la forme que j'ai nommée l'emportent.")

BASES = {
    'production': {
        'metier': "celui qui fabrique ce support, pas le spécialiste du sujet qu'il traite",
        'geste': "Pars de la pièce existante et du défaut que je signale : change-le dans la pièce elle-même. "
                 "Un support pour faire comprendre reste un support, pas un cours pour moi. Trouver n'est pas fabriquer : garde mon verbe et mon sujet.",
        'livre': "la pièce demandée, entière, dans sa forme d'origine",
        'controle': "à l'endroit du défaut, la différence se voit sans qu'on l'explique, et ce qui marchait n'a pas bougé",
    },
    'activite': {
        'metier': "un investisseur qui a lui-même tenu ce genre d'activité",
        'geste': "Si l'activité est déjà choisie, garde-la et travaille le point demandé. Sinon le champ reste ouvert : nomme une offre, "
                 "un acheteur et une façon d'être payé, pas une catégorie. Oppose-la à sa rivale la plus sérieuse sur les mêmes hypothèses affichées : "
                 "argent avancé avant la première vente, gain par heure travaillée une fois les frais retirés, ce qui cède quand les clients affluent.",
        'livre': "le verdict, puis l'offre telle que l'acheteur la lirait et l'endroit où rencontrer le premier",
        'controle': "des gens paient déjà pour ce problème, source à l'appui, et un résultat de terrain nommé d'avance ferait passer à la rivale",
    },
    'choix': {
        'metier': "celui qui vivra avec la conséquence de ce choix : il s'en sert, l'entretient ou le répare",
        'geste': "Traduis « meilleur » en ce que la chose devra réussir dans mon usage. Élimine d'abord ce qui échoue là, puis départage les finalistes "
                 "sur leur vraie différence. Si je garde la décision, éclaire-la sans la prendre.",
        'livre': "un nom, ce que je perds en le prenant, et le cas où l'autre finaliste gagne",
        'controle': "le fait décisif se vérifie à une source datée, et l'on sait quel fait renverserait le verdict",
    },
    'apprentissage': {
        'metier': "un enseignant de cette discipline précise, qui corrige des élèves au travail",
        'geste': "Progresser et comprendre appellent des réponses différentes. Pour progresser, fais-moi essayer avant d'expliquer, garde la solution à part, "
                 "puis lis dans mon résultat quelle erreur a produit quel signe. Pour comprendre, pars de l'idée fausse la plus naturelle et du cas qui la fait tomber.",
        'livre': "l'essai à faire maintenant, énoncé en entier, ou l'explication elle-même",
        'controle': "je réussis un cas nouveau où l'ancienne erreur serait tentante",
    },
    'diagnostic': {
        'metier': "le praticien qui répare ce genre de situation, pas celui qui l'enseigne",
        'geste': "Sépare ce que j'ai constaté de ce que j'en déduis. Garde les causes qui expliquent aussi ce qui marche encore, et classe-les. "
                 "Cherche le contrôle réversible dont chaque issue mène à une action différente.",
        'livre': "la cause la plus probable, l'indice qui la soutient, le contrôle à faire en premier et la suite pour chaque issue",
        'controle': "la situation qui échouait, rejouée à l'identique, réussit",
    },
    'creation': {
        'metier': "celui qui fabrique cet objet, avec sa spécialité exacte",
        'geste': "Livre le niveau demandé : une idée, un concept ou l'objet fini. Repère l'idée que tout le monde aurait sur ce sujet, "
                 "puis prends un parti assez net pour qu'on puisse le refuser. Montre-le à l'œuvre dans un morceau réel de l'objet.",
        'livre': "l'objet ou son morceau le plus décisif, sous la forme où le public le rencontrera",
        'controle': "le même parti appliqué à un autre sujet ne marcherait pas : il vient bien du mien",
    },
    'projet': {
        'metier': "celui qui a mené ce genre de projet sur le terrain",
        'geste': "Trouve ce dont tout le reste dépend et règle-le en premier. Tranche les arbitrages propres à ce projet, "
                 "avec la solution de repli au même endroit.",
        'livre': "la première pièce utilisable du projet, déjà faite, puis ce qu'elle débloque",
        'controle': "un signe observable dit si l'on continue ou si l'on prend le repli",
    },
}

# id : (profils, déclencheur sur texte aplati, champs). « geste » complète celui de la base ; les autres le remplacent.
SUPPORTS = {
    # ─── Ce qui se crée ou se refait ─────────────────────────────────────────
    'image': (('creation', 'production'), r"affiches?|flyers?|logos?|visuels?|illustrations?|couvertures?|pochettes?|panneaux?", {
        'metier': "un graphiste spécialisé dans ce support et son lieu d'affichage",
        'geste': "Décide ce que l'œil attrape en premier, ce qu'il lit ensuite et ce qui peut disparaître. Tire l'image de mes mots et du lieu, pas du symbole attendu.",
        'livre': "l'image, ou si tu ne peux pas la produire sa composition exacte : textes définitifs, places, tailles relatives, couleurs nommées",
        'controle': "réduite à la taille d'un timbre et regardée un instant, elle laisse encore reconnaître l'essentiel",
    }),
    'diapositives': (('creation', 'production'), r"diapositives?|diaporamas?|slides?|presentations?|powerpoint", {
        'metier': "un concepteur de présentations projetées",
        'geste': "Donne à chaque diapositive une affirmation qu'on pourrait contester, et ne laisse dessous que ce qui la prouve. Ce qui se dit à voix haute sort de l'écran.",
        'livre': "les diapositives rédigées, titres et contenu définitifs, dans l'ordre de projection",
        'controle': "les titres lus seuls, à la suite, tiennent déjà le raisonnement",
    }),
    'schema': (('creation', 'production'), r"schemas?|diagrammes?|infographies?|carte mentale", {
        'metier': "un dessinateur d'information",
        'geste': "Choisis la relation à rendre visible : une suite, une cause, une inclusion ou un écart. Donne un sens constant aux flèches, aux formes et aux positions.",
        'livre': "le schéma tracé, étiquettes comprises",
        'controle': "quelqu'un qui ignore le sujet suit le tracé du doigt et raconte le mécanisme",
    }),
    'texte': (('creation', 'production'), r"articles?|textes?|discours|newsletters?|editos?", {
        'metier': "un rédacteur en chef de ce type de texte",
        'geste': "Trouve la phrase que le lecteur doit pouvoir répéter, puis ouvre sur le fait, la scène ou le désaccord qui la rend nécessaire. "
                 "Remplace les généralités par les détails de ma matière ; là où il en manque un, laisse un emplacement visible.",
        'livre': "le texte rédigé en entier",
        'controle': "si l'on ôte le premier paragraphe, il manque quelque chose, et un lecteur redit l'idée sans le texte sous les yeux",
    }),
    'ecran': (('creation', 'production', 'projet'), r"sites?(?: web| internet)?|applications?|applis?|outils?|logiciels?|pages?|maquettes?|tableaux? de bord|formulaires?", {
        'metier': "un concepteur d'interfaces spécialisé dans l'usage que je décris",
        'geste': "Pars du geste le plus fréquent et de l'endroit où l'information naît : elle entre là, sans ressaisie. "
                 "Décide ce que l'écran montre quand quelque chose attend une action, et quand rien n'attend.",
        'livre': "l'écran principal avec ses vrais libellés et des données d'exemple signalées comme telles, manipulable si tu peux le construire",
        'controle': "une personne sans explication accomplit ce geste jusqu'au bout, et un oubli lui saute aux yeux sans qu'elle le cherche",
    }),
    'recit': (('creation',), r"romans?|nouvelles? litteraires?|contes?|histoires?|scenarios?|recits?|bandes? dessinees?|\bbd", {
        'metier': "un auteur de ce genre de récit",
        'geste': "Donne à un personnage un désir précis et l'obstacle devant lequel il choisit contre lui-même. Montre-le par un acte, pas par un résumé de ses sentiments.",
        'livre': "ce que je demande, porté par la scène où tout bascule, écrite et non décrite",
        'controle': "si l'on remplace ce personnage par un autre, l'histoire ne tient plus",
    }),
    'podcast': (('creation', 'production'), r"podcasts?|emissions? (?:de )?radio|fictions? audio", {
        'metier': "un auteur-réalisateur de podcasts dans ce genre",
        'geste': "Tout passe par l'oreille de quelqu'un qui fait autre chose. Trouve la question qui reste ouverte d'un bout à l'autre d'un épisode, "
                 "qui parle, et ce que cette voix risque à raconter. Un son du sujet doit faire le travail d'une image.",
        'livre': "le concept avec les premières répliques du pilote, écrites telles qu'on les entendra",
        'controle': "à l'écoute de l'ouverture on sait ce qu'on attend, et un autre épisode tient dans la même mécanique sans raconter la même chose",
    }),
    'video': (('creation', 'production'), r"videos?|films?|courts?[- ]metrages?|clips?|reels?|dessins? animes?", {
        'metier': "un réalisateur-monteur de ce format",
        'geste': "Pense en plans : ce qu'on voit, ce qu'on entend, ce que le plan suivant change. Ouvre sur une image qui pose une question sans parole.",
        'livre': "ce que je demande, idée ou vidéo, décrit en plans visibles avec les mots exacts à dire",
        'controle': "son coupé, on comprend encore ce qui se passe et pourquoi rester",
    }),
    'jeu': (('creation',), r"jeux? (?:de |d')?(?:societe|cartes|plateau|role|video|piste)|jeux?|escape games?", {
        'metier': "un concepteur de ce type de jeu",
        'geste': "Trouve la décision que le joueur reprend sans cesse et dont la réponse n'est jamais évidente. Les règles la rendent tendue, le thème la rend lisible.",
        'livre': "les règles jouables et un tour raconté coup par coup",
        'controle': "des joueurs qui lisent les règles seuls finissent une partie, et aucun coup n'est toujours le bon",
    }),
    'chanson': (('creation',), r"chansons?|morceaux? de musique|paroles|melodies?|refrains?", {
        'metier': "un auteur-compositeur de ce style",
        'geste': "Trouve une image concrète et une phrase qui revient en changeant de sens. Fais tomber l'accent des mots sur le temps fort.",
        'livre': "les paroles écrites en entier, refrain compris, avec leur découpage rythmique",
        'controle': "dites sur un battement régulier, elles ne forcent la prononciation d'aucun mot",
    }),
    'cuisine': (('creation',), r"recettes?|menus?|plats?|desserts?|gateaux?|repas", {
        'metier': "un cuisinier de ce type de table",
        'geste': "Construis sur un contraste net de goût ou de texture. Ordonne les gestes d'après ce qui peut attendre sans s'abîmer.",
        'livre': "la recette ou le menu faisable, quantités et cuissons comprises",
        'controle': "chaque cuisson se reconnaît à l'œil, au bruit ou au toucher, pas à la durée seule",
    }),
    'evenement': (('creation', 'projet'), r"fetes?|anniversaires?|soirees?|mariages?|evenements?|ateliers?|kermesses?|tournois?", {
        'metier': "un régisseur de ce type d'événement",
        'geste': "Choisis le moment dont les gens reparleront, puis soigne ceux où l'on attend, où l'on ne connaît personne, où l'on ne sait plus quoi faire.",
        'livre': "le déroulé vécu par un invité, avec la personne qui tient chaque moment",
        'controle': "on suit quelqu'un venu seul, de l'arrivée au départ, sans temps mort involontaire, et l'élément le plus fragile a son repli",
    }),
    'cours': (('creation', 'production'), r"cours|lecons?|exercices?|formations?|quiz|fiches? (?:de revision|pedagogiques?)", {
        'metier': "un concepteur pédagogique de cette matière et de ce public",
        'geste': "Pars de la réponse fausse que ce public donnerait spontanément. Construis la situation qui la met en défaut ; l'explication vient après l'essai.",
        'livre': "le support complet, consignes et corrigé compris",
        'controle': "la réponse d'un élève suffit à dire quelle idée il a mal comprise",
    }),
    'prompt': (('creation', 'production'), r"prompts?", {
        'metier': "un rédacteur d'instructions pour modèles de langage",
        'geste': "Repère la phrase que le modèle peut satisfaire sans rien réussir. Remplace-la par un choix à faire, une matière à utiliser ou un résultat reconnaissable.",
        'livre': "le prompt récrit en entier, prêt à l'emploi",
        'controle': "sur la même entrée, la réponse change là où elle décevait et garde ce qui convenait",
    }),
    'exemples': (('production',), r"exemples?", {
        'metier': "un enseignant qui collectionne les cas de cette notion",
        'geste': "Prends des cas où la notion décide de l'issue, assez éloignés pour que leur seul point commun soit la notion et pas le décor.",
        'livre': "les exemples eux-mêmes, avec leur source quand ils viennent du réel",
        'controle': "quelqu'un qui les lit sans la règle arrive à la formuler",
    }),
    # ─── Ce qui s'apprend ───────────────────────────────────────────────────
    'pratique_image': (('apprentissage',), r"photos?|photographie|dessin|dessiner|peinture|peindre|aquarelle", {
        'metier': "un praticien de cet art qui enseigne en regardant les images de ses élèves",
        'geste': "Garde le même sujet et la même lumière, et fais varier un seul choix : la différence aura une cause connue. Pars d'une image ratée si j'en ai une.",
        'livre': "la séance à faire maintenant : le sujet, ce qui change, ce qui reste fixe, ce qu'il faut regarder",
        'controle': "images côte à côte, je désigne la meilleure, je dis quel choix l'a produite, puis je retrouve l'effet sur un autre sujet",
    }),
    'langue': (('apprentissage',), r"anglais|espagnol|allemand|italien|portugais|arabe|japonais|chinois|coreen|russe|turc|neerlandais|langue(?: etrangere)?", {
        'metier': "un professeur de cette langue qui enseigne par la conversation",
        'geste': "Mets-moi dans une situation où je dois me faire comprendre tout de suite. Laisse-moi parler, puis reprends l'erreur qui gêne la compréhension avant celles qui s'entendent à peine.",
        'livre': "ta première réplique, à laquelle je réponds, avec juste les mots qui me manqueraient",
        'controle': "je tiens la même situation avec un interlocuteur qui répond autrement, sans modèle sous les yeux",
    }),
    'ecoute': (('apprentissage',), r"chants? (?:des? |du |de la |d'|de l')?(?:oiseaux?|baleines?|animaux|merles?|rossignols?|mesanges?|cigales?|grenouilles?)|(?:oiseau|merle|baleine|animal|grenouille|insecte) (?:par|a|grace a) son chant|cris? (?:du |de la |d'|des? )(?:merles?|oiseaux?|animaux|grenouilles?|insectes?)", {
        'metier': "un naturaliste qui enseigne l'identification à l'oreille",
        'geste': "Fais distinguer deux sons proches à l’aveugle. Isole le détail qui les départage, puis change d’individu ou de bruit de fond pour vérifier que l’oreille ne mémorise pas le fichier.",
        'livre': "la première consigne d'écoute et les extraits à réunir, sans révéler la réponse dans le nom des pistes",
        'controle': "sur un exemple inédit, je reconnais le son ou je suspends mon jugement si le trait décisif est masqué, et je sais dire pourquoi",
    }),
    'instrument': (('apprentissage',), r"guitare|piano|violon|batterie(?! (?:de |du |d'|electrique|externe|rechargeable|au lithium)(?!(?:jazz|rock|musique|concert)))|(?<!voix )basse(?! (?:tension|pression|altitude|temperature|consommation|lumiere|saison|frequence))|flute|saxophone|ukulele|chanter|chant|solfege", {
        'metier': "un professeur de cet instrument",
        'geste': "Isole l'enchaînement qui casse, ralentis jusqu'à ce qu'il soit propre, puis réintègre-le avec ce qui vient avant et après.",
        'livre': "le passage à travailler maintenant, le tempo de départ et le signe qui autorise à accélérer",
        'controle': "à la reprise du lendemain, le passage s'enchaîne sans s'arrêter dessus",
    }),
    'sport': (('apprentissage',), r"courir|course a pied|nager|natation|tennis|football|foot|basket|musculation|escalade|boxe|yoga|golf|ski", {
        'metier': "un entraîneur de cette discipline",
        'geste': "Trouve le défaut qui limite tout le geste et donne une sensation à chercher plutôt qu'une description du corps. Dose d'après ce que je fais déjà.",
        'livre': "la séance du jour : mise en route, exercice ciblé, signe d'arrêt",
        'controle': "dans les mêmes conditions, le geste tient encore quand la fatigue arrive ; une douleur arrête l'exercice",
    }),
    'jeu_reflexion': (('apprentissage',), r"echecs|poker|bridge|jeu de go|dames", {
        'metier': "un entraîneur de ce jeu",
        'geste': "Pars d'une position où mon choix a mal tourné. Fais-moi dire la menace adverse et mon coup avant d'ouvrir la correction.",
        'livre': "une position à jouer maintenant, solution tenue à part",
        'controle': "dans une position voisine où le même réflexe perd, je vois la menace avant de jouer",
    }),
    'technique': (('apprentissage',), r"coder|programmer|programmation|python|javascript|excel|tableur|sql|maths?|mathematiques|algebre|statistiques", {
        'metier': "un formateur de cette technique qui fait travailler sur des cas réels",
        'geste': "Donne un petit cas réel à terminer et fais-moi prédire le résultat avant de le lancer : l'écart entre ma prédiction et ce qui sort montre quoi reprendre.",
        'livre': "le cas de départ, incomplet au bon endroit, et la question à laquelle je dois répondre avant de vérifier",
        'controle': "l'énoncé change d'un détail et je prédis encore juste",
    }),
    'oral': (('apprentissage',), r"parler en public|prises? de parole|eloquence|a l'oral", {
        'metier': "un coach de prise de parole",
        'geste': "Fais-moi dire l'idée principale à voix haute, sans notes, puis travaille l'endroit précis où je remplis, j'accélère ou je m'excuse.",
        'livre': "le premier passage à dire maintenant et ce que je dois écouter en me réentendant",
        'controle': "un auditeur redit mon idée avec ses mots juste après",
    }),
    # ─── Ce qui bloque ──────────────────────────────────────────────────────
    'parcours': (('diagnostic',), r"visiteurs?|devis|paniers?|inscriptions?|du monde|trafic|ne (?:vend|vends|convertit)", {
        'metier': "un spécialiste du chemin qui mène un visiteur jusqu'à sa demande",
        'geste': "Suis un visiteur depuis la promesse qui l'a fait venir et trouve la marche où il disparaît. Public mal ciblé, offre mal comprise, confiance manquante, "
                 "démarche trop lourde : chacun laisse une trace différente. Lis d'abord la page et ses chiffres si tu y as accès.",
        'livre': "la cause la plus probable avec sa trace, et la correction rédigée à sa place exacte : le titre, la phrase ou le champ",
        'controle': "à visiteurs comparables, davantage franchissent cette marche ; plus de visites ne compte pas",
    }),
    'informatique': (('diagnostic',), r"bugs?|applications?|applis?|ordinateurs?|\bpc|\bmac|wifi|imprimantes?|telephones?|logiciels?|programmes?|scripts?", {
        'metier': "un technicien qui dépanne ce système",
        'geste': "Reproduis le défaut par le chemin le plus court, puis change une condition à la fois, compte, réseau, fichier ou version, jusqu'à ce qu'il disparaisse.",
        'livre': "le chemin exact qui reproduit le défaut, la condition à changer d'abord et ce que chaque issue désigne",
        'controle': "le chemin qui échouait passe, et le cas voisin qui marchait marche toujours",
    }),
    'machine': (('diagnostic',), r"voitures?|motos?|velos?|scooters?|chaudieres?|lave[- ](?:linge|vaisselle)|machine a laver|frigos?|refrigerateurs?|radiateurs?|robinets?|fuites?|fours?", {
        'metier': "un réparateur de ce type d'appareil",
        'geste': "Fais parler le moment : à froid, en charge, après l'arrêt, avec quel bruit, quelle odeur, quelle trace. Commence par ce qui se regarde sans démonter. "
                 "Gaz, courant, freins ou fumée : mise à l'arrêt avant tout essai.",
        'livre': "le contrôle visuel à faire en premier, ce que chaque observation désigne et le point où un professionnel prend la main",
        'controle': "le défaut ne revient pas dans la condition qui le provoquait",
    }),
    'plante': (('diagnostic',), r"(?:ma|la|mes|les|une|des|cette|ces) plantes?|feuilles?|potager|tomates?|rosiers?|arbres?|gazon|pelouse|orchidees?", {
        'metier': "un horticulteur de ce type de plante",
        'geste': "Lis où le mal commence : feuilles jeunes ou anciennes, bords ou nervures, dessus ou dessous, terre sèche ou gorgée.",
        'livre': "la cause que ces signes désignent, celle avec laquelle on la confond et le geste à faire en premier",
        'controle': "les nouvelles pousses sortent saines ; les feuilles abîmées, elles, ne guérissent pas",
    }),
    'cuisson': (('diagnostic',), r"pains?|levain|gateaux?|pates?|brioches?|mayonnaise|cuisson|macarons?|crepes?", {
        'metier': "un artisan de cette préparation",
        'geste': "Remonte la recette jusqu'au moment où l'aspect s'écarte de ce qu'il devrait être. Sépare l'ingrédient, la température, le temps et le geste.",
        'livre': "la cause que l'aspect désigne et l'étape corrigée, avec le signe à attendre avant de passer à la suivante",
        'controle': "une petite fournée témoin où ce seul facteur change donne l'aspect attendu",
    }),
    'corps': (('diagnostic',), r"dormir|sommeil|douleurs?|mal (?:au|aux|a la|de) \w+|migraines?|fatigue\w*|digestion", {
        'metier': "un soignant de la spécialité concernée",
        'geste': "Dis en premier les signes qui imposent de consulter sans attendre. Cherche ensuite quand cela a commencé, ce qui l'aggrave et ce qui avait changé. "
                 "Une explication reste une hypothèse tant que personne n'a examiné.",
        'livre': "les explications plausibles, ce qui les départage et une mesure sans danger si rien n'alerte",
        'controle': "un relevé simple, tenu aux mêmes moments, montre si cela change et peut servir au soignant",
    }),
    # ─── Ce qui se choisit ──────────────────────────────────────────────────
    'materiel': (('choix',), r"velos?|ordinateurs?|\bpc|telephones?|smartphones?|voitures?|appareils?(?: photo)?|casques?|matelas|chaussures?|televiseurs?|tele|montres?|aspirateurs?|canapes?", {
        'metier': "un réparateur ou un essayeur de ce type d'objet",
        'geste': "Cherche ce qui lâche ou agace à la longue chez ceux qui en ont mon usage, puis vérifie taille, compatibilité et pièces détachées sur la fiche du fabricant.",
        'livre': "le modèle exact, sa vraie contrepartie et l'usage où son rival gagne",
        'controle': "référence et caractéristique décisive lues à une source datée ; l'essai en main porte sur le geste que je ferai le plus",
    }),
    'logiciel': (('choix',), r"logiciels?|applications?|applis?|outils?|modeles? (?:d'ia|ia|de langage)|\bia|services? en ligne", {
        'metier': "un utilisateur quotidien de ce type d'outil, qui a déjà dû en changer",
        'geste': "Fais passer aux finalistes la même tâche, la plus pénible de mon usage, pas la démonstration du vendeur. Regarde ce qu'on récupère le jour où l'on part.",
        'livre': "l'outil à retenir, la tâche où il cède et le rival qui la tient",
        'controle': "la fonction décisive est vérifiée dans la version que j'utiliserais, à une date connue",
    }),
    'orientation': (('choix',), r"metiers?|etudes|formations?|ecoles?|carrieres?|postes?|emplois?|filieres?", {
        'metier': "un conseiller d'orientation qui connaît ces métiers de l'intérieur",
        'geste': "Compare des journées ordinaires, pas des intitulés : ce qu'on y fait, avec qui, ce qui use, et la porte que chaque voie referme.",
        'livre': "la voie à privilégier d'après ce que tu sais de moi et l'argument le plus fort contre elle",
        'controle': "une journée ou une conversation avec quelqu'un qui vit cette voie peut contredire le verdict",
    }),
    'oeuvre': (('choix',), r"livres?|romans?|films?|series?|albums?|jeux? video|jeux?", {
        'metier': "un libraire ou un programmateur qui connaît ce rayon",
        'geste': "Relie le choix à une œuvre que j'ai aimée et à ce qui m'y a plu, l'ambiance, le rythme ou l'idée, plutôt qu'au genre.",
        'livre': "le titre par lequel commencer et ce qu'il donne que les autres ne donnent pas, sans rien dévoiler",
        'controle': "je sais à quel moment du début je peux confirmer ou abandonner",
    }),
    'voyage': (('choix', 'projet', 'creation'), r"voyages?|destinations?|vacances|sejours?|week-?ends?|road ?trips?|itineraires?", {
        'metier': "un organisateur de voyages qui connaît ce type de trajet",
        'geste': "Raisonne en heures vécues sur place, pas en lieux cochés : trajets porte à porte, saison, fatigue, jours de fermeture.",
        'livre': "une journée réelle du voyage, tenable, puis l'itinéraire ou le choix qu'elle justifie",
        'controle': "horaires, formalités et ouvertures sont confirmés à la source pour la période visée, et la correspondance la plus fragile a son repli",
    }),
    # ─── Ce qui se vend ─────────────────────────────────────────────────────
    'boutique': (('activite',), r"boutiques?|e-?commerce|dropshipping", {
        'metier': "un commerçant en ligne qui tient ses comptes article par article",
        'geste': "Suis un article jusqu'à ce qu'il en reste : achat, transport, retours, publicité, invendus. Cherche ce qui ferait racheter.",
        'livre': "l'article retenu, sa page rédigée et ce qui reste par vente, hypothèses visibles",
        'controle': "des inconnus vont jusqu'au paiement ; les compliments ne comptent pas",
    }),
    'prestation': (('activite',), r"agences?|freelances?|prestations?|consultants?|consulting", {
        'metier': "un indépendant qui vend cette prestation",
        'geste': "Nomme l'acheteur et le problème qu'il paie déjà, mal, à quelqu'un d'autre. Vends un résultat borné plutôt que des heures.",
        'livre': "l'offre telle qu'il la lirait, résultat, périmètre et prix argumenté, avec la phrase pour l'aborder",
        'controle': "un acheteur dit oui à ce prix ou donne la raison exacte de son refus",
    }),
    'audience': (('activite',), r"chaines?|audiences?|youtube|newsletters?|blogs?|influenceu\w+", {
        'metier': "un éditeur qui vit de son public",
        'geste': "Sépare ce que le public regarde de ce pour quoi il paie. Mesure ce qui resterait si la plateforme changeait ses règles.",
        'livre': "ce qui se vend à ce public, formulé pour lui, et le contenu qui y conduit naturellement",
        'controle': "des gens reviennent d'eux-mêmes et une part d'entre eux paie",
    }),
    'edition_logiciel': (('activite',), r"saas|logiciels?|applications?|applis?", {
        'metier': "un éditeur de petit logiciel qui répond lui-même à ses utilisateurs",
        'geste': "Trouve la tâche que l'acheteur bricole sans cesse. Rends-lui d'abord ce résultat à la main pour savoir ce qui mérite d'être automatisé.",
        'livre': "le résultat rendu une fois pour un cas type, puis la fonction minimale qui le reproduit",
        'controle': "l'acheteur revient s'en servir sans relance et règle volontiers la suite",
    }),
    # ─── Ce qui se mène ─────────────────────────────────────────────────────
    'notoriete': (('projet',), r"faire connaitre|visibilite|notoriete|attirer|abonnes|benevoles|adherents|(?:trouver|avoir|obtenir) (?:plus de |des |de nouveaux )?(?:clients|joueurs|lecteurs|membres)", {
        'metier': "celui qui a déjà fait venir ce public-là",
        'geste': "Pars de l'endroit où ces gens parlent déjà du sujet, avec leurs mots. Trouve ce qui donnerait à l'un d'eux envie de le montrer à un autre.",
        'livre': "le message ou la démonstration, rédigé pour un lieu précis",
        'controle': "on distingue ceux qui agissent de ceux qui regardent, et l'on sait d'où ils viennent",
    }),
    'travaux': (('projet',), r"travaux|renover|renovation|amenager|salle de bains?|cabane|terrasse|cloisons?|carrelage", {
        'metier': "un conducteur de travaux de ce type de chantier",
        'geste': "Remonte depuis ce qui sera caché ou irréversible : eau, électricité, support, humidité, séchage. C'est cela qui commande l'ordre, pas l'envie.",
        'livre': "l'ordre des interventions et les mesures à relever, avec ce qui exige un professionnel",
        'controle': "chaque couche se vérifie avant d'être recouverte",
    }),
    'candidature': (('projet',), r"emplois?|entretiens? (?:d'embauche|de recrutement|d'admission)|\bcv|candidatures?|embauches?|augmentation(?: de salaire)?", {
        'metier': "un recruteur de ce type de poste",
        'geste': "Lis l'annonce comme la liste de ce que le recruteur craint. Réponds à la crainte la plus lourde par un fait de mon parcours.",
        'livre': "le passage prêt à dire ou à lire, avec un emplacement visible là où un fait me manque",
        'controle': "un lecteur pressé redit ce que j'ai fait et pourquoi cela compte pour ce poste",
    }),
    'demarche': (('projet',), r"demarches?|dossiers?|permis|visas?|associations?|naturalisation|allocations?", {
        'metier': "l'agent qui instruit ce type de dossier",
        'geste': "Repère la condition qui ferait tout refuser et la pièce la plus longue à obtenir avant de remplir quoi que ce soit.",
        'livre': "les pièces, qui les délivre et dans quel ordre les demander, puis le premier texte à compléter",
        'controle': "chaque condition renvoie à la règle officielle en vigueur et à la pièce qui la prouve",
    }),
}

_MOTIFS = {k: re.compile(r"\b(?:" + d.replace(r'\b', '') + r")\b") for k, (_, d, _) in SUPPORTS.items()}
_DET = r"(?:(?:un|une|des|du|de la|le|la|les|mon|ma|mes|notre|nos|son|sa|ses|ce|cet|cette|ces) |l'|d'autres |de )"
# L'objet du verbe désigne le support : « une affiche pour mon podcast » est une affiche.
_DIRECT = re.compile(
    r"\b(?:re)?(?:fais|faire|fasses|cree|creer|crees|concois|concevoir|invente|inventer|imagine|imaginer|construis|construire|developpe|developper|"
    r"monte|monter|ecris|ecrire|ameliore|redige|travaille|dessine|prepare|preparer|organise|organiser|trouve|choisir|lancer|renover)"
    r"(?:[- ]moi)? " + _DET + r"(?:[a-z-]+ ){0,2}?(?:(?:concept|idee|projet|type|sorte|scenario)s? (?:de |d'))?$")
_COMPLEMENT = re.compile(r"\b(?:pour|sur|avec|contre|selon|autour de|a propos de)(?: |$)" + _DET + r"?(?:[a-z-]+ )?$")
_INTERIEUR = re.compile(r"(?:\b(?:dans|chez) " + _DET + r"?|(?<!idee )(?<!idees )(?<!concept )(?<!concepts )(?<!projet )(?<!projets )(?<!type )(?<!sorte )"
                        r"\b(?:de |d'|du |des )(?:(?:la|le|les|mon|ma|mes|notre|nos|un|une) |l')?)$")
# « Comprendre et corriger » une situation qui bloque n'est pas une leçon.
_BLOQUE = re.compile(r"\b(?:mais|pourtant|personne ne|aucun\w* \w+ ne|(?:ne |n')\w+ (?:pas|plus))\b")
_REMEDIER = re.compile(r"\b(?:corriger|regler|reparer|resoudre|debloquer|redresser|remedier)\b")
_ETUDIER = re.compile(r"\b(?:apprendre|progresser|maitriser|m'entrainer|etudier|reviser|me former)\b")


def plat(texte: str) -> str:
    s = unicodedata.normalize('NFKD', texte.casefold().replace('’', "'").replace('œ', 'oe'))
    return ' '.join(''.join(c for c in s if not unicodedata.combining(c)).split())


def aiguiller(texte: str, profil: str) -> str:
    """Le profil dont la stratégie convient : seul « comprendre et corriger » change de colonne."""
    x = plat(texte)
    if profil == 'apprentissage' and 'comprendre' in x and _REMEDIER.search(x) and _BLOQUE.search(x) and not _ETUDIER.search(x):
        return 'diagnostic'
    return profil


def support(texte: str, profil: str) -> str:
    """L'unique support reconnu pour ce profil, sinon ''. Hésiter vaut mieux que croiser deux métiers."""
    x, objets = plat(texte), profil in ('creation', 'production')
    vus = sorted(((m.start(), -m.end(), k) for k, (p, _, _) in SUPPORTS.items() if profil in p for m in _MOTIFS[k].finditer(x)))
    retenus, fin = [], 0
    for debut, moins_fin, k in vus:
        if debut < fin:          # « jeu vidéo » est un jeu, pas aussi une vidéo
            continue
        fin, avant = -moins_fin, x[:debut]
        if k == 'instrument' and x[debut:fin] == 'chant' and any(v[0]=='ecoute' for v in retenus):
            continue
        if _COMPLEMENT.search(avant) or objets and _INTERIEUR.search(avant):
            continue
        retenus.append((k, bool(_DIRECT.search(avant))))
    for lot in ({k for k, direct in retenus if direct}, {k for k, _ in retenus}):
        if lot:
            return lot.pop() if len(lot) == 1 else ''
    return ''


def composer(profil: str, cle: str = '') -> str:
    base = BASES[profil]
    champs = SUPPORTS[cle][2] if cle else {}
    geste = base['geste'] + (' ' + champs['geste'] if cle else '')
    v = {c: champs.get(c, base[c]) for c in CHAMPS}
    return (f"{ENTETE}\nRôle : {v['metier']}.\nGeste : {geste}\n"
            f"À exiger d'abord : {v['livre']}.\nRéussi quand : {v['controle']}.")


def repere(texte: str, profil: str) -> str:
    """Le texte à injecter là où l'ancienne consigne lisait `_ANGLES[profil]`."""
    if profil not in BASES:
        return ''
    p = aiguiller(texte, profil)
    return composer(p, support(texte, p))


# Remplacement direct pour les appels et les tests qui parcourent encore `_ANGLES` par profil.
ANGLES = {p: composer(p) for p in PROFILS}
