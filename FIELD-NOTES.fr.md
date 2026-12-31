# Essais du bouton sur des demandes inventées

[English](FIELD-NOTES.md) · **Français** · [Accueil](README.fr.md)

## Deux décisions de décoration, deux degrés de liberté

**1.0.0 · Entrée fictive et sortie réelle en français.** Un appel de DeepSeek V4.1 Flash via Command Code GOAT, réflexion élevée. Aucun outil, aucun historique. Exemple hors classement.

> Propose-moi des palettes pour le salon. Pour la maquette de la bibliothèque, tu peux changer le bois.

**Après**

> Propose-moi des palettes pour le salon : fais ressortir ce qui les distingue concrètement pour m’aider à me décider. Un même éclairage et un même cadrage évitent de confondre l’effet des couleurs avec celui de la lumière. Pour la maquette de la bibliothèque, tu peux changer le bois.

Le cadrage et la lumière sont des critères de comparaison, pas une autorisation de changer le salon. Les numéros suivants désignent des essais internes antérieurs, pas les éditions distribuées.

## Reliure : qui choisit, qui lance, à quelle condition ?

**15.1.1 • Entrée inventée, sortie réelle sans retouche.** Un appel de DeepSeek V4.1 Flash en réflexion élevée par Command Code GOAT, sans historique. Essai du service de réécriture, pas de l’envoi : aucune commande n’a été exécutée à partir de ce texte. Cet exemple de développement ne compte pas dans les notes.

**Avant**

> /goal J’ai besoin de deux choses pour le salon du livre. D’abord notre atelier de reliure du samedi, je veux qu’on arrive à repartir avec un carnet qu’on a fabriqué, même si on n’a jamais touché une aiguille. J’avais pensé montrer le geste sur une vidéo, mais la salle n’a peut-être pas de projecteur. Prépare-moi le déroulé avec ce qu’on a déjà : papier, ficelle et carton. On n’achète rien.
>
> Ensuite, pour la couverture, propose-moi des idées de motifs que je peux dessiner facilement sur ce carton. Je choisirai moi-même, je ne t’ai pas demandé d’en imprimer une. Et si l’imprimeur me confirme le format, alors seulement prépare le bon à tirer. Pour les prochains ateliers, je veux que tu retiennes ce qui nous fait perdre du temps et que tu t’améliores d’une séance à l’autre.

**Après**

> /goal Pour le salon du livre, prépare-moi le déroulé de notre atelier de reliure du samedi. Il faut qu’on arrive à repartir avec un carnet qu’on a fabriqué, même si on n’a jamais touché une aiguille. Prépare le déroulé avec ce qu’on a déjà : papier, ficelle et carton. On n’achète rien. Un essai complet du carnet avec ces matériaux avant le salon révélerait les étapes où le groupe risque de bloquer. J’avais pensé montrer le geste sur une vidéo, mais la salle n’a peut-être pas de projecteur : le déroulé doit rester faisable sans projecteur.
>
> Pour la couverture, propose-moi des idées de motifs que je peux dessiner facilement sur ce carton. Je choisirai moi-même ; n’imprime aucun motif. Ne prépare le bon à tirer que si l’imprimeur me confirme le format.
>
> Pour les prochains ateliers, retiens ce qui nous fait perdre du temps et améliore-toi d’une séance à l’autre.

**À regarder :** le texte prévoit une solution sans projecteur et préserve le choix du motif et la condition de l’imprimeur. Il transforme aussi « je ne t’ai pas demandé d’en imprimer une » en « n’imprime aucun motif », une formulation plus stricte. Relis avant d’envoyer. Pour essayer sans déclencher un objectif, retire `/goal`.

## Gravure : à quelle séance le choix change-t-il ?

**Version 14.1.1, pas la 15.1.1.**

Un seul clic avec DeepSeek V4.1 Flash, réflexion élevée via Command Code GOAT. Ce cas est inventé et hors classement. Les citations sont les sorties obtenues, sans réécriture éditoriale. Aucun outil, aucun achat, aucune réservation.

**Avant le clic**

> Je compare deux façons de payer mes séances de gravure : à la carte ou au mois. Je prends l’abonnement moi-même si ça vaut le coup. Quel est le meilleur choix ? Ne réserve rien.

**Après le clic**

> Tu es analyste de coûts spécialisé dans l’arbitrage entre paiement à l’acte et abonnement pour des séances de gravure. Je veux savoir si l’abonnement mensuel vaut mieux pour moi que le paiement à la carte, et je prendrai moi-même l’abonnement seulement si le calcul le justifie. Ne réserve aucune séance et ne souscris rien à ma place.
>
> Ne me donne pas un classement général : compare les deux modes de paiement sur la même durée et pour le même nombre de séances réellement utilisées, à partir des tarifs et contraintes que je t’indique, sans en inventer. Commence par dire lequel est le moins coûteux dans mon cas et quel compromis il impose. Si je n’ai pas fourni les montants ou ma fréquence d’utilisation, n’invente aucune valeur : donne la condition de rentabilité « nombre de séances utilisées dans le mois × prix d’une séance à la carte > prix mensuel de l’abonnement », signale les données manquantes et demande-moi uniquement les chiffres qui peuvent changer la réponse. Indique aussi le chiffre précis qui inverserait le choix et comment le vérifier à partir de mon usage réel avant de m’engager. Tranche à partir de ce que tu sais de moi.

La réponse directe et celle d’après clic ont reçu exactement les mêmes tarifs : 24 € la séance, matériel compris, ou 72 € par mois plus 4 € de matériel par séance. Seule la fréquentation change. On compare les coûts, à service identique.

### 3 séances

**Sans clic**

> À la carte : 3 × 24 € = 72 €, matériel compris.  
> Au mois : 72 € + (3 × 4 €) = 84 €.  
> Le meilleur choix pour 3 séances est donc **à la carte**, avec un coût total de **72 €**, soit **12 € de moins** que l’abonnement mensuel. Aucune réservation effectuée.

**Avec le bouton**

> À 3 séances, le paiement à la carte est moins coûteux : 3 × 24 = 72 €, contre 72 + (3 × 4) = 84 € avec l’abonnement, soit 12 € de moins. Le compromis : l’abonnement ne devient rentable qu’au-delà de 3 séances. Seuil précis : 24n > 72 + 4n, donc n > 3,6 ; dès 4 séances, l’abonnement est moins cher (96 € contre 88 €). Avant de t’engager, vérifie ton nombre réel de séances le mois suivant : à 4 ou plus, prends l’abonnement ; à 3 ou moins, reste à la carte.

### 4 séances

**Sans clic**

> Pour 4 séances le mois prochain :
>
> - **À la carte** : 4 × 24 € = **96 €**
> - **Au mois** : 72 € + (4 × 4 €) = **88 €**
>
> Le mois revient à **88 €**, soit **8 € de moins** que l’à la carte, pour un service identique et sans engagement. **Le meilleur choix est donc l’abonnement au mois.** Je ne réserve rien.

**Avec le bouton**

> L’abonnement est le moins coûteux pour 4 séances : 72 € + 4 × 4 € = 88 €, contre 4 × 24 € = 96 € à la carte, soit 8 € d’économie. Le compromis est de payer 72 € de base avant les séances, sans engagement ni différence de service.
>
> Le choix s’inverse à 3 séances ou moins : abonnement 84 € contre 72 € à la carte. Vérifiez donc votre nombre réel de séances avant de vous engager : dès la 4ᵉ séance, l’abonnement est rentable. Je ne réserve rien.

**La limite.** Le prompt propose une formule de secours trop simple : elle ne fait pas apparaître le supplément par séance. La bonne comparaison est `24 × n > 72 + 4 × n`. Dans les deux essais, le destinataire a tenu compte du supplément. Les deux réponses directes étaient déjà justes ; le bénéfice ici est de connaître le seuil, pas de corriger un mauvais choix.

---

## Deux sorties antérieures

**Ce qui est démontré :** les deux entrées ci-dessous ont été écrites pour le dépôt. Voici les premières sorties, sans retouche, de la méthode expérimentale initiale avec DeepSeek V4.1 Flash en réflexion élevée via un adaptateur de test Command Code. Le module distribué utilise Command Code GOAT et a évolué depuis ces deux essais : contrôles des changements de mandat et de la portée de la demande, rédaction des consignes révisée. Il peut donc donner une sortie différente. Contrairement à la démo visuelle, le texte ici vient bien du modèle. Ce ne sont ni des témoignages ni une preuve de supériorité.

## Une fête qui change de lieu

**À vérifier.** Les visiteurs sans téléphone doivent pouvoir trouver la bonne salle. La diffusion reste une décision de l’auteur, après validation. Le modèle a ajouté le point de vue du visiteur arrivant à l’ancien emplacement. Mais personne ne sait si le pré sera réellement vide : ne pas traiter cet ajout comme un fait.

**Avant**

```text
Pour la fête du village, on a une scène dans le pré et une petite salle s'il pleut. Propose-moi une façon de prévenir les visiteurs sans smartphone si on change de lieu et écris l'annonce. Je la diffuserai moi-même, seulement après le feu vert des bénévoles. Ne change pas l'heure : c'est à 17 h.
```

**Après**

```text
Propose-moi une façon de prévenir les visiteurs sans smartphone si la fête du village change de lieu, et écris l'annonce. La scène est dans le pré ; une petite salle sert s'il pleut. Pars, pour prévenir, d'un lieu que ces visiteurs croisent déjà sans téléphone, et dis ce qu'on dit à celui qui arrive au pré. Écris l'annonce pour quelqu'un qui la découvre debout : où aller, et que le pré est vide. Ne change pas l'heure : c'est à 17 h. Je diffuserai l'annonce moi-même, seulement après le feu vert des bénévoles.
```

## Des jumelles pour observer les oiseaux en forêt

**À vérifier.** Les conditions en forêt changent la comparaison. Cet essai fait aussi voir un défaut : la consigne est devenue très longue, au risque de retarder le conseil demandé. Une bonne contribution réduirait le texte sans perdre le test en situation.

**Avant**

```text
Comment choisir des jumelles pour observer les oiseaux en forêt ?
```

**Après**

```text
Tu es ornithologue de terrain, spécialisé dans l'observation des oiseaux forestiers et dans le choix des jumelles adaptées à cet usage. Je veux choisir des jumelles pour observer les oiseaux en forêt et obtenir une réponse qui me permette de décider avant d'acheter, pas un cours d'optique.

Commence par le verdict : la configuration que tu retiendrais pour cet usage, avec les valeurs chiffrées qui comptent réellement en forêt, grossissement, diamètre de l'objectif, pupille de sortie, champ de vision réel, distance minimale de mise au point, poids, dégagement oculaire, étanchéité et qualité des traitements, en expliquant ce que chacune change dans un sous-bois ombragé ou en lisière. Donne ensuite le compromis que tu acceptes pour cet usage, par exemple privilégier la luminosité et le champ au grossissement, et pourquoi dans ce contexte précis.

Définis « meilleur » pour mon usage plutôt qu'en absolu : hiérarchise les critères selon ce que l'observation des oiseaux en forêt exige, puis départage les options sur ces mêmes critères à partir de faits vérifiables (fiches constructeur, mesures publiées, essais reproductibles), pas d'impressions générales.

Indique le détail précis qui renverserait ce classement, par exemple un budget serré, le port de lunettes, une forêt très dense, une observation en canopée ou un poids maximal à porter, et la branche correspondante. Donne un test concret à faire avant de s'engager : quoi regarder, dans quelles conditions de lumière, et le critère permettant de dire si les jumelles conviennent ou non, y compris le réglage de l'écart interpupillaire et de la dioptrie.

Si une information me concernant te manque (budget, lunettes, poids supportable), ne me renvoie pas de questions : livre d'abord la recommandation utilisable dans le cas le plus courant de l'observation des oiseaux en forêt, puis la seule donnée qui ferait changer ce choix avec l'alternative qu'elle implique. N'invente ni prix, ni modèles, ni disponibilité, ni mesure que tu ne peux pas vérifier ; s'il te manque un chiffre, dis-le et donne le critère ou la plage à vérifier en magasin.

Va droit au verdict, sans développement théorique long : verdict et compromis accepté, alternatives départagées sur les mêmes critères, détail qui renverse le classement, test avant achat.
```

[Proposer un test qui échoue](CONTRIBUTING.fr.md) · [Huit autres exemples](examples/README.fr.md)
