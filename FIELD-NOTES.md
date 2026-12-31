# Real runs on fictional drafts

**English** · [Français](FIELD-NOTES.fr.md) · [Home](README.md)

<a id="workshop"></a>
## 1.3.0 · Recognise a song, not a list

Same made-up draft, two public builds. Outputs below are verbatim in French. One high-reasoning DeepSeek V4.1 Flash call via Command Code GOAT per example, no chat history or local cues. These examples are not part of the [evaluation](EVALUATION.md).

> Aide-moi à concevoir un atelier pour apprendre à reconnaître le chant des oiseaux.

<details>
<summary>1.1.1 · 221 words · 74.2 s</summary>

```text
Tu es ornithologue de terrain et formateur en identification auditive des oiseaux. Je veux concevoir un atelier pour apprendre à reconnaître le chant des oiseaux. Mes ressources, mon expérience et ma situation sont des variables, pas des faits. Commence par le diagnostic concret de l’erreur caractéristique : distingue confondre deux espèces aux chants proches de prendre une variation du chant d’une même espèce pour une autre espèce, et dis laquelle ton atelier doit d’abord entraîner dans mon cas et pourquoi. Fonde ce diagnostic sur ce que tu sais déjà de moi ou sur ma première tentative ; si tu n’as ni l’un ni l’autre, explicite l’hypothèse de départ qui permet déjà de répondre, sans la transformer en fait. Pour l’atelier, ne mélange pas deux approches : s’il vise à faire progresser, commence par un exercice précis à essayer tout de suite, sans souffler la solution, puis adapte la correction à ce qui est fait et propose une nouvelle situation où la même erreur serait tentante ; s’il vise à faire comprendre, donne une explication vivante, un exemple et le cas voisin où l’intuition échoue. Va au point qui distingue le choix d’un professionnel de celui d’un novice : préfère une décision applicable et son risque concret à une grille théorique. Privilégie le choix motivé et l’objet de l’atelier plutôt qu’un rapport.
```

</details>

<details>
<summary>1.3.0 · 590 words · 77.2 s</summary>

```text
Tu es spécialiste de pédagogie de l’identification acoustique des oiseaux à l’oreille, capable de transformer des critères d’écoute en séquences d’apprentissage et en épreuves vérifiables. Je veux concevoir un atelier pour apprendre à reconnaître le chant des oiseaux. Rends-moi l’atelier prêt à animer, trame, consignes, extraits à réunir, clé séparée et critères de réussite, pour que je puisse le dérouler avec un débutant et constater ses progrès sans reconstruire la progression. Commence par la première consigne d’écoute et par la liste des extraits à réunir ; le nom des pistes ne doit révéler ni l’oiseau ni la réponse. Décris ces extraits par ce qu’ils doivent contenir et faire varier, non par un résumé interchangeable du chant.

Sépare deux visées dans l’atelier. Pour progresser, la consigne me fait essayer avant toute explication ; la solution reste à part ; le retour part de ma réponse pour nommer l’erreur précise et le signe acoustique qui l’a produite. Pour comprendre, fais-moi partir de l’idée fausse la plus naturelle, puis mets-la à l’épreuve du cas qui la fait tomber. Fais distinguer à l’aveugle deux sons proches ; isole le détail qui les départage ; puis change l’individu ou le bruit de fond pour vérifier que mon oreille ne mémorise pas le fichier. Adapte ces opérations au but d’une identification transférable, pas à un mot isolé.

Pour que le retour ne se réduise pas à « juste » ou « faux », construis une matrice de confusion des paires proches : ce qui les sépare, comment le trait décisif peut être masqué, quel indice externe peut induire une fausse reconnaissance, et quelle phrase de retour relie mon erreur au signe entendu. Ajoute au moins un cas trompeur où le trait le plus saillant n’est pas le trait décisif, afin que l’atelier fasse départager deux interprétations concurrentes au lieu de récompenser la seule ressemblance globale. Prévois aussi ce que je dois dire quand le trait décisif est masqué : une règle de suspension du jugement, distincte d’une identification forcée.

L’épreuve finale porte sur un exemple inédit : je reconnais le son ou je suspends mon jugement si le trait décisif est masqué, et je sais dire pourquoi. Conçois le test, pas ses résultats : choisis le format de l’extrait, le moment où la clé est montrée et la formulation de la justification attendue, sans souffler la réponse. Fais en sorte qu’un tiers qui suit la fiche puisse mener l’épreuve et constater la réussite à partir de ce que j’entends et de ce que je dis.

Avant de fixer la trame, confronte les contraintes : une consigne qui garde la solution à part peut empêcher de comprendre l’erreur si le retour n’est pas assez structuré ; varier l’individu ou le fond sonore peut rendre le son méconnaissable ; un nom de piste neutre peut devenir ambigu. Montre dans la fiche elle-même comment ces tensions sont résolues, et si une étape est impossible avec les extraits disponibles, remplace-la par une variante qui préserve le même apprentissage.

Appuie-toi sur ce que tu sais déjà des critères acoustiques et des formats d’écoute, et utilise les données disponibles même si elles ne figurent pas dans ma demande. Présente les faits vérifiables comme tels et les choix de conception, formulations et estimations comme des propositions ; avance par hypothèse explicite ou variante pertinente sans me renvoyer un questionnaire ni me demander de faire la recherche à ta place. Livre l’atelier lui-même, pas un avis ni un plan : les consignes, les épreuves, la clé et les critères doivent apparaître dans le rendu.
```

</details>

**What changed.** A learner might recognise the recording, not the bird. The new prompt asks to vary the individual bird or the background noise, then check what the listener can actually hear. An earlier attempt borrowed “starting tempo” from music practice. We fixed the mix-up and reran this example outside the scored trial. **Watch for overreach:** a confusion matrix may be too much for an introductory workshop.

## A long prompt for a short answer

> J’ai besoin d’un texte d’accueil pour la soirée du club d’astronomie de vendredi. Les gens arrivent de nuit et ils traversent le parking avec leur téléphone allumé. Le mois dernier on a perdu du temps à attendre de revoir les étoiles. Fais un grand discours avec le programme… non, plutôt quelques phrases que je pourrai dire à l’entrée. Je veux qu’un enfant comprenne à quoi faire attention et pourquoi. Pas de liste de matériel, et on ne traverse pas le parking dans le noir. Laisse-moi annoncer le programme après.

<details>
<summary>1.3.0 · 401 words · 66.9 s</summary>

```text
Tu es rédacteur de médiation scientifique pour l’oral, spécialisé dans les messages d’accueil très courts que des enfants peuvent comprendre. Mon objectif est d’obtenir, pour la soirée du club d’astronomie de vendredi, le texte exact que je dirai moi-même à l’entrée. Rends-moi donc, sans commentaire ni mode d’emploi, quelques phrases prêtes à être prononcées : les personnes arrivent de nuit et traversent le parking avec leur téléphone allumé, et je veux qu’elles sachent à quoi faire attention et pourquoi, y compris un enfant.

Le point à faire tenir est précis : on ne traverse pas le parking dans le noir, mais le mois dernier on a perdu du temps à attendre de revoir les étoiles, dans ce contexte où les téléphones restent allumés. Ton texte ne doit donc pas se laisser lire comme une invitation à traverser dans le noir, ni comme un message qui rendrait la lumière des téléphones indifférente. Fais apparaître dans le rendu le lien concret entre le geste demandé et ce qu’il permet ou évite, avec des mots qu’un enfant peut saisir et redire. Ne tranche pas ces deux exigences par une phrase générale qui laisserait l’auditeur choisir lui-même le geste à faire.

Écris pour être dit à l’oral, pas pour être affiché. Une phrase ne doit dépendre ni d’un panneau, ni d’un support, ni d’une liste. Pas de liste de matériel : si un mot ne sert qu’à nommer un objet ou un accessoire sans aider à comprendre l’attention demandée, retire-le. Le message doit rester utilisable pour toutes les personnes qui arrivent, pas devenir une version enfantine séparée.

Ne mentionne aucun programme, horaire, activité, consigne de placement ou ordre de passage : je réserve cela pour après l’accueil et je l’annoncerai moi-même. Donne un seul texte final, dans un français oral simple, sans note d’intention, sans variante et sans m’adresser la parole : ce sont les phrases que je prononcerai.

Avant de le livrer, éprouve-le sur les cas qui le rendraient séduisant mais inutilisable : un enfant qui ne saurait pas quoi surveiller, une formulation qui ferait oublier le danger du parking sombre, une autre qui ferait oublier le temps d’attente pour revoir les étoiles, ou une phrase qui laisserait entendre que le programme est déjà annoncé. Ajuste le texte pour que chacun de ces défauts ne s’y trouve pas. N’ajoute aucun chiffre, aucune durée, aucune cause ou aucun fait que je ne t’ai pas donnés.
```

</details>

The prompt follows the spoken correction. It asks for a few sentences a child can understand without suggesting they cross the car park in the dark. The author keeps the programme announcement. **Watch for drift:** the prompt also rules out directions on where to stand or who goes first. The draft did not expressly exclude them.

**Exact task, no expansion.** The input and output were identical:

> Recopie mot pour mot : la porte bleue reste fermée.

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
