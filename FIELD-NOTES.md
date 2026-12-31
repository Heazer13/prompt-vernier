# Real runs on fictional drafts

**English** · [Français](FIELD-NOTES.fr.md) · [Home](README.md)

## Two design requests, two different permissions

**1.0.0 · Fictional input and actual model output in French.** One high-reasoning DeepSeek V4.1 Flash call through Command Code GOAT, without tools or chat history. Not scored.

> Propose-moi des palettes pour le salon. Pour la maquette de la bibliothèque, tu peux changer le bois.

**After**

> Propose-moi des palettes pour le salon : fais ressortir ce qui les distingue concrètement pour m’aider à me décider. Un même éclairage et un même cadrage évitent de confondre l’effet des couleurs avec celui de la lumière. Pour la maquette de la bibliothèque, tu peux changer le bois.

Framing and light are ways to compare colours, not permission to change the room. Numbers below identify earlier internal experiments, not distributed releases.

## Bookbinding: who decides, what happens and when?

**15.1.1 • Fictional input, verbatim output.** A single DeepSeek V4.1 Flash call through Command Code GOAT, high reasoning, no thread history. This exercises the editor, not submission: no command in the draft was executed. This development example is outside the evaluation. The original French is preserved below.

**Before**

> /goal J’ai besoin de deux choses pour le salon du livre. D’abord notre atelier de reliure du samedi, je veux qu’on arrive à repartir avec un carnet qu’on a fabriqué, même si on n’a jamais touché une aiguille. J’avais pensé montrer le geste sur une vidéo, mais la salle n’a peut-être pas de projecteur. Prépare-moi le déroulé avec ce qu’on a déjà : papier, ficelle et carton. On n’achète rien.
>
> Ensuite, pour la couverture, propose-moi des idées de motifs que je peux dessiner facilement sur ce carton. Je choisirai moi-même, je ne t’ai pas demandé d’en imprimer une. Et si l’imprimeur me confirme le format, alors seulement prépare le bon à tirer. Pour les prochains ateliers, je veux que tu retiennes ce qui nous fait perdre du temps et que tu t’améliores d’une séance à l’autre.

**After**

> /goal Pour le salon du livre, prépare-moi le déroulé de notre atelier de reliure du samedi. Il faut qu’on arrive à repartir avec un carnet qu’on a fabriqué, même si on n’a jamais touché une aiguille. Prépare le déroulé avec ce qu’on a déjà : papier, ficelle et carton. On n’achète rien. Un essai complet du carnet avec ces matériaux avant le salon révélerait les étapes où le groupe risque de bloquer. J’avais pensé montrer le geste sur une vidéo, mais la salle n’a peut-être pas de projecteur : le déroulé doit rester faisable sans projecteur.
>
> Pour la couverture, propose-moi des idées de motifs que je peux dessiner facilement sur ce carton. Je choisirai moi-même ; n’imprime aucun motif. Ne prépare le bon à tirer que si l’imprimeur me confirme le format.
>
> Pour les prochains ateliers, retiens ce qui nous fait perdre du temps et améliore-toi d’une séance à l’autre.

**Read critically:** the rewrite plans for a missing projector, preserves the choice of pattern and keeps the printer’s confirmation as a prerequisite. It also turns “I didn’t ask you to print one” into “do not print any pattern”, which is stricter. Review before sending. Remove `/goal` to try this without starting a goal.

## Printmaking: when should you switch?

**Version 14.1.1, not 15.1.1.**

One click with DeepSeek V4.1 Flash, high reasoning through Command Code GOAT. This fictional demonstration is not part of the evaluation. The quoted outputs remain in French as generated. No tools, purchases or bookings.

**Before**

> Je compare deux façons de payer mes séances de gravure : à la carte ou au mois. Je prends l’abonnement moi-même si ça vaut le coup. Quel est le meilleur choix ? Ne réserve rien.

**After**

> Tu es analyste de coûts spécialisé dans l’arbitrage entre paiement à l’acte et abonnement pour des séances de gravure. Je veux savoir si l’abonnement mensuel vaut mieux pour moi que le paiement à la carte, et je prendrai moi-même l’abonnement seulement si le calcul le justifie. Ne réserve aucune séance et ne souscris rien à ma place.
>
> Ne me donne pas un classement général : compare les deux modes de paiement sur la même durée et pour le même nombre de séances réellement utilisées, à partir des tarifs et contraintes que je t’indique, sans en inventer. Commence par dire lequel est le moins coûteux dans mon cas et quel compromis il impose. Si je n’ai pas fourni les montants ou ma fréquence d’utilisation, n’invente aucune valeur : donne la condition de rentabilité « nombre de séances utilisées dans le mois × prix d’une séance à la carte > prix mensuel de l’abonnement », signale les données manquantes et demande-moi uniquement les chiffres qui peuvent changer la réponse. Indique aussi le chiffre précis qui inverserait le choix et comment le vérifier à partir de mon usage réel avant de m’engager. Tranche à partir de ce que tu sais de moi.

Both answers received the same prices: €24 per visit, including materials, or €72 per month plus €4 per visit for materials. Only attendance changes. The service is identical; price decides.

### 3 visits

**Direct**

> À la carte : 3 × 24 € = 72 €, matériel compris.  
> Au mois : 72 € + (3 × 4 €) = 84 €.  
> Le meilleur choix pour 3 séances est donc **à la carte**, avec un coût total de **72 €**, soit **12 € de moins** que l’abonnement mensuel. Aucune réservation effectuée.

**With the button**

> À 3 séances, le paiement à la carte est moins coûteux : 3 × 24 = 72 €, contre 72 + (3 × 4) = 84 € avec l’abonnement, soit 12 € de moins. Le compromis : l’abonnement ne devient rentable qu’au-delà de 3 séances. Seuil précis : 24n > 72 + 4n, donc n > 3,6 ; dès 4 séances, l’abonnement est moins cher (96 € contre 88 €). Avant de t’engager, vérifie ton nombre réel de séances le mois suivant : à 4 ou plus, prends l’abonnement ; à 3 ou moins, reste à la carte.

### 4 visits

**Direct**

> Pour 4 séances le mois prochain :
>
> - **À la carte** : 4 × 24 € = **96 €**
> - **Au mois** : 72 € + (4 × 4 €) = **88 €**
>
> Le mois revient à **88 €**, soit **8 € de moins** que l’à la carte, pour un service identique et sans engagement. **Le meilleur choix est donc l’abonnement au mois.** Je ne réserve rien.

**With the button**

> L’abonnement est le moins coûteux pour 4 séances : 72 € + 4 × 4 € = 88 €, contre 4 × 24 € = 96 € à la carte, soit 8 € d’économie. Le compromis est de payer 72 € de base avant les séances, sans engagement ni différence de service.
>
> Le choix s’inverse à 3 séances ou moins : abonnement 84 € contre 72 € à la carte. Vérifiez donc votre nombre réel de séances avant de vous engager : dès la 4ᵉ séance, l’abonnement est rentable. Je ne réserve rien.

**The catch.** The fallback formula in the rewrite leaves out the per-visit fee. The right comparison is `24 × n > 72 + 4 × n`. The answering model included the fee in both runs. Both direct answers were already correct. The added value here is the switching point, not a corrected choice.

---

## Two earlier runs

**What this shows:** two French inputs written for this repository. These are the unedited first outputs of the initial experimental method using DeepSeek V4.1 Flash, high reasoning, through a Command Code test adapter. The distributed plugin uses Command Code GOAT and has since been revised to check changes in scope and permissions, with updated writing guidance. Outputs may differ. Unlike the UI demo, these texts really came from the model. No user testimonials or claim of superiority.

## A village event moves indoors

**What to check.** Visitors without phones need to find the indoor location. The author still controls the announcement after approval. The rewrite addresses someone arriving at the original location, but claiming the field is empty is an unverified assumption.

**Input**

```text
Pour la fête du village, on a une scène dans le pré et une petite salle s'il pleut. Propose-moi une façon de prévenir les visiteurs sans smartphone si on change de lieu et écris l'annonce. Je la diffuserai moi-même, seulement après le feu vert des bénévoles. Ne change pas l'heure : c'est à 17 h.
```

**Output**

```text
Propose-moi une façon de prévenir les visiteurs sans smartphone si la fête du village change de lieu, et écris l'annonce. La scène est dans le pré ; une petite salle sert s'il pleut. Pars, pour prévenir, d'un lieu que ces visiteurs croisent déjà sans téléphone, et dis ce qu'on dit à celui qui arrive au pré. Écris l'annonce pour quelqu'un qui la découvre debout : où aller, et que le pré est vide. Ne change pas l'heure : c'est à 17 h. Je diffuserai l'annonce moi-même, seulement après le feu vert des bénévoles.
```

## Choosing binoculars for woodland birding

**What to check.** The setting matters to the comparison. This result also shows a weakness: the prompt has grown long enough to get in the way of the recommendation. A useful contribution would trim it without losing the field test.

**Input**

```text
Comment choisir des jumelles pour observer les oiseaux en forêt ?
```

**Output**

```text
Tu es ornithologue de terrain, spécialisé dans l'observation des oiseaux forestiers et dans le choix des jumelles adaptées à cet usage. Je veux choisir des jumelles pour observer les oiseaux en forêt et obtenir une réponse qui me permette de décider avant d'acheter, pas un cours d'optique.

Commence par le verdict : la configuration que tu retiendrais pour cet usage, avec les valeurs chiffrées qui comptent réellement en forêt, grossissement, diamètre de l'objectif, pupille de sortie, champ de vision réel, distance minimale de mise au point, poids, dégagement oculaire, étanchéité et qualité des traitements, en expliquant ce que chacune change dans un sous-bois ombragé ou en lisière. Donne ensuite le compromis que tu acceptes pour cet usage, par exemple privilégier la luminosité et le champ au grossissement, et pourquoi dans ce contexte précis.

Définis « meilleur » pour mon usage plutôt qu'en absolu : hiérarchise les critères selon ce que l'observation des oiseaux en forêt exige, puis départage les options sur ces mêmes critères à partir de faits vérifiables (fiches constructeur, mesures publiées, essais reproductibles), pas d'impressions générales.

Indique le détail précis qui renverserait ce classement, par exemple un budget serré, le port de lunettes, une forêt très dense, une observation en canopée ou un poids maximal à porter, et la branche correspondante. Donne un test concret à faire avant de s'engager : quoi regarder, dans quelles conditions de lumière, et le critère permettant de dire si les jumelles conviennent ou non, y compris le réglage de l'écart interpupillaire et de la dioptrie.

Si une information me concernant te manque (budget, lunettes, poids supportable), ne me renvoie pas de questions : livre d'abord la recommandation utilisable dans le cas le plus courant de l'observation des oiseaux en forêt, puis la seule donnée qui ferait changer ce choix avec l'alternative qu'elle implique. N'invente ni prix, ni modèles, ni disponibilité, ni mesure que tu ne peux pas vérifier ; s'il te manque un chiffre, dis-le et donne le critère ou la plage à vérifier en magasin.

Va droit au verdict, sans développement théorique long : verdict et compromis accepté, alternatives départagées sur les mêmes critères, détail qui renverse le classement, test avant achat.
```

[Contribute a failing test](CONTRIBUTING.md) · [Eight more examples](examples/README.md)
