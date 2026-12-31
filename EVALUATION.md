# Does the click help? / Le clic aide-t-il ?

## 1.3.0 · Prompt quality and answer quality / Qualité du prompt et de la réponse

**Prompts: 10 cases. Answers: only 9 complete cases, descriptive only.** One downstream answer hit the output limit on all three attempts. The study could not qualify B. No missing value was estimated.

**Shipped: Vernier A.** A is the previously deployed rewrite method; B is an alternative that varies the brief based on how much the writer has specified. The release includes the selected method plus reliability fixes. No general improvement in answers is guaranteed.

**Prompts : 10 cas. Réponses : 9 dossiers complets, résultats descriptifs uniquement.** Une réponse en aval a atteint la limite de génération aux trois essais. L’étude ne permet pas de retenir B. Aucune valeur manquante n’est estimée.

**Méthode livrée : Vernier A.** A est la méthode déjà utilisée sur le poste de test. B est une variante qui adapte la consigne au niveau de précision de la demande. Les correctifs de fiabilité sont distincts du choix de méthode. Aucune garantie de gain général sur les réponses.

| Rewrite / Réécriture | Prompt / 10 | Answer / Réponse / 10 (9 cases / cas) |
|---|---:|---:|
| Vernier B | 8.375 | 7.917 |
| Prompt Master | 7.750 | — |
| **Vernier A** | 7.600 | 8.361 |
| Sharpen | 7.575 | — |
| Be Ambitious | 7.500 | — |
| Master Prompt Mod | 7.275 | — |
| Prompt Optimizer | 7.150 | — |

**Answer without a rewrite / Réponse sans réécriture : 9.069/10.** Not a rating of the writer or of any dictation tool. / Il ne s’agit pas d’une note de la personne ni du logiciel de dictée.

| Vernier A compared with / Vernier A face à | Wins / Gains | Ties / Égalités | Losses / Pertes |
|---|---:|---:|---:|
| Prompt · Prompt Master | 6 | 1 | 3 |
| Answer · no rewrite / Réponse · sans clic | 1 | 5 | 3 |

| Briefs / Demandes | A · Answer / Réponse | B · Answer / Réponse | No click / Sans clic |
|---|---:|---:|---:|
| 6 of 7 detailed / 6 détaillées sur 7 | 8.667 | 7.875 | 9.146 |
| 3 open / ouvertes | 7.750 | 8.000 | 8.917 |

**What happened / Ce qui s’est passé**

B scored higher on prompts but lower than A on answers in both paired runs. We kept A. Both trail the unedited input on mean answer quality in these nine cases. A helped with a revision schedule but overcomplicated a mediation agreement. A mystery rubric required a theft; both methods sometimes yielded an accident. Neither the brief nor the case file explicitly ruled that out. We kept the original penalty. Another answer turned a request for caution into a definitive refusal even though the draft had not been rewritten.

B obtient de meilleures notes sur les prompts mais de moins bonnes réponses que A sur chacun des deux passages disponibles en commun. Nous conservons A. Les deux méthodes restent en dessous du texte initial pour la réponse moyenne sur ces neuf cas. A aide sur le planning de révision, mais alourdit un accord de médiation. Sur une énigme, le barème exigeait un vol : les deux méthodes ont parfois proposé un accident. La consigne et le dossier ne l’excluaient pas formellement. Nous gardons néanmoins la pénalité initiale. Un autre texte de réponse transforme une demande de prudence en refus définitif : le brouillon avait été restitué sans changement.

**A click includes its failures.** A returned 7 rewrites out of 10; two were rejected by local checks and one timed out. B returned 9 out of 10; one timed out. In these cases the original draft went forward unchanged, counting as a tie against unedited input. Median wall time for all attempts under concurrent benchmark load: 89.7 s (A) and 71.7 s (B). This is not a prediction for an individual click. The selected method’s accepted prompts ranged from 500 to 763 words. No points were awarded for length.

**Les échecs du clic sont inclus.** A a produit 7 réécritures sur 10 : deux refus locaux et un dépassement de délai. B en a produit 9 sur 10 : un dépassement de délai. Dans ces cas le texte initial reste dans le champ et compte comme une égalité face au témoin. En charge, médiane des dix essais : 89,7 s (A) et 71,7 s (B), pas une prévision pour un clic isolé. Les prompts acceptés de la méthode retenue font de 500 à 763 mots. Aucune prime à la longueur.

<details>
<summary>How to read the test · Comment lire le test</summary>

Ten new fictional French requests, seven detailed and three open. One prompt per method per case. DeepSeek V4.1 Flash, high reasoning through Command Code. Five single-click adaptations, not the interactive applications: no follow-up interview, visible plan or optional project lookup. Master Prompt Mod uses Be Ambitious. These are not five independent models. No personal cues or chat history. Only the answering model saw the case file, and only answer judges had the grading criteria. Two answers requested per distinct input for A, B and the original, not for the five references: “—” means not measured. Same input in the same case and pass shares a response and a score. No tools. Kimi K3.2 Flash and Qwen 3.8 Flash graded anonymised texts in opposite orders; style can still reveal a method. Two draws do not turn ten cases into twenty.

Dix demandes inédites fictives en français, sept détaillées et trois ouvertes. Un prompt par méthode et par cas. DeepSeek V4.1 Flash, réflexion élevée via Command Code. Cinq adaptations au clic et non les logiciels interactifs complets : ni entretien, ni plan visible ni recherche facultative dans le projet. Master Prompt Mod reprend Be Ambitious. Pas de repères personnels ni de fil. Le réécriveur n’avait pas accès au dossier. Le destinataire recevait ce dossier sans les critères des juges. Deux réponses demandées pour chaque entrée distincte parmi A, B et le texte initial, aucune pour les cinq autres méthodes dans cette série (« — »). Un même texte dans un même cas et un même passage reçoit la même réponse et la même note. Aucun outil. Kimi K3.2 Flash et Qwen 3.8 Flash ont noté des textes anonymes dans des ordres opposés, avec un risque de reconnaissance du style. Les deux passages ne font pas vingt cas.

- **Prompt:** fidelity 3, task-specific expertise 4, testable outcome 2, usability 1. **Answer:** request and constraints 2, case-specific criteria 6, practical use 2. Average per case across judges and, for answers, both runs. Differences below half a point in either direction count as ties.
- **Prompt :** fidélité 3, expertise propre à la tâche 4, résultat vérifiable 2, utilisabilité 1. **Réponse :** consigne et contraintes 2, critères du dossier 6, usage réel 2. Moyenne par cas sur les deux juges et, pour les réponses, les deux passages. Un écart strictement inférieur à un demi-point vaut égalité.
- **Selection:** B needed prompts within 0.5 of A and the strongest reference or better, a 0.25-point gain and more wins than losses on detailed answers versus A, no mean drop on either detailed pass, higher overall answer means and more wins than losses against both A and unedited input, with no confirmed critical drift. Otherwise keep A. B vs A answers, wins / ties / losses: 2 / 5 / 2.
- **Choix écrit avant le test :** B devait rester à un demi-point près de A et de la meilleure référence ou faire mieux sur les prompts. Sur les réponses détaillées : au moins 0,25 point de gain et plus de gains que de pertes contre A, sans baisse moyenne sur aucun des deux passages. Sur l’ensemble des réponses : moyenne supérieure et plus de gains que de pertes contre A et contre le texte initial, aucun glissement grave confirmé. Sinon conserver A. Gains / égalités / pertes de B face à A sur les réponses : 2 / 5 / 2.

The first answer on the incomplete case and its ratings are retained but excluded from both answer averages. Scores count individual grades, including ties on duplicate texts.

La première réponse du dossier incomplet et ses notes sont conservées mais écartées des moyennes des deux passages. Le total inclut les notes identiques attribuées aux textes identiques.

80 prompt entries · 51 completed answer generations out of 52 planned · 274 scores · 5 interrupted calls logged separately · 1 malformed grading batches kept out. Incomplete calls were retried with the same input, never to replace a valid output. Scores measure completed answers, not first-attempt availability. The blind prompts were checked by offline replay on both packages: this checks which requests went out and which rewrites would be shown, not another model run. Raw study material is not bundled.

80 entrées de prompts, 51 générations de réponses complètes sur 52 prévues et 274 notes. Interruptions de service journalisées à part : 5. Lots de notation hors format écartés : 1. Reprises à demande identique, jamais de remplacement d’une réponse valide. Les notes portent sur les réponses complètes, pas sur la fiabilité du premier essai. Les dix sorties de la méthode choisie ont été rejouées hors ligne sur les deux éditions : mêmes demandes au modèle et mêmes résultats destinés au champ, sans nouveau tirage. Les pièces brutes de l’épreuve restent hors du dépôt.

</details>

### Earlier comparison with 1.1.1 / Comparaison précédente avec la 1.1.1

On **ten other fictional drafts**, A averaged **8.850** for prompts, versus **5.800** for the public 1.1.1 method and **8.025** for the strongest reference, Sharpen. A beat 1.1.1 on all ten. Answer means on one pass: A 9.000, 1.1.1 8.900, unedited input 9.125. One answer from the Master Prompt Mod adaptation hit the generation limit and was unavailable. The comparison is not complete across all methods. The same prompts and their handling were checked by offline replay on both release packages. Different cases, different trials: do not pool or subtract the scores.

Sur **dix autres dictées fictives**, A obtient **8,850** sur les prompts contre **5,800** pour la méthode de la version publique 1.1.1 et **8,025** pour la meilleure référence, Sharpen. A bat la 1.1.1 sur les dix dictées. Réponses sur un passage : A 9,000, 1.1.1 8,900, texte sans clic 9,125. Une réponse de l’adaptation de Master Prompt Mod a atteint la limite de génération et manque à l’appel. La comparaison des réponses n’est donc pas complète sur toutes les méthodes. Les demandes au modèle et les prompts rendus ont été vérifiés par rejeu hors ligne sur les deux éditions. Ces deux séries portent sur des cas différents : ne pas fusionner les notes ni interpréter leur différence comme une évolution.

## 1.1.1 · Local cues / Repères locaux

The tests exercise topic matching, opt-out, provider input and draft restoration. They do not measure answer quality. The scores below are for the previous release only.

Les tests vérifient la sélection du sujet, la désactivation, le contenu envoyé au modèle et la restauration du brouillon. Ils ne mesurent pas la qualité des réponses. Les notes ci-dessous concernent uniquement la version précédente.

## 1.0.0 · First edition / Première édition

**Highest mean here, not a universal win.** Two models rated the answers to 12 new French drafts in blind, opposite orders. We excluded all 60 earlier test inputs. One run per distinct prompt, 96 answers and 48 separate grading calls. Five adapted GitHub prompts, not five complete apps. The first release starts at 1.0.0. Larger version numbers below are earlier internal experiments.

**Meilleure moyenne sur cet essai, pas de victoire générale.** Douze dictées en français gardées à part, après exclusion des 60 précédentes. Deux modèles ont reçu les variantes anonymes dans des ordres opposés. Une génération par demande distincte, 96 réponses, 48 évaluations par lot. Les cinq méthodes sont adaptées au clic. Les numéros élevés ci-dessous désignent des prototypes antérieurs à la première édition 1.0.0.

Scores are for the answers. W/T/L counts are from Vernier’s perspective. / Notes des réponses. Les gains, égalités et pertes se lisent du point de vue de Vernier.

| Method / Méthode | Mean / Moyenne | W / G | T / É | L / P |
|---|---:|---:|---:|---:|
| Prompt Vernier 1.0.0 | 8.792 | — | — | — |
| Be Ambitious | 8.000 | 6 | 4 | 2 |
| Prompt Optimizer | 7.854 | 7 | 5 | 0 |
| Earlier prototype / Ancien prototype (11.2.2) | 7.521 | 8 | 3 | 1 |
| Prompt Master | 7.396 | 8 | 3 | 1 |
| Sharpen | 6.917 | 10 | 2 | 0 |
| Master Prompt Mod | 6.646 | 9 | 3 | 0 |

**Without rewriting / Sans réécriture :** 8.458/10. Δ +0.333/10. 4 wins / gains, 7 ties / égalités, 1 loss / perte. Never a score for a person or dictation software. / La note ne porte ni sur la personne ni sur le logiciel de dictée.

The pre-set numerical bar was met against Prompt Master, Sharpen, Master Prompt Mod and the previous internal baseline, not against Be Ambitious, Prompt Optimizer or unedited input. Both judges preferred Vernier on average to each of the five adaptations. Private inputs, no desktop actions or personal context. See [protocol](#protocol).

Les seuils chiffrés fixés avant tirage sont atteints face à Prompt Master, Sharpen, Master Prompt Mod et l’ancien prototype, pas face à Be Ambitious, Prompt Optimizer ou au texte initial. Chaque juge place Vernier devant les cinq adaptations en moyenne. Pas d’accès au bureau ni au contexte personnel. Voir le [protocole](#protocole).

**Two caveats / Deux limites.** One high-scoring answer assumed an operating system. One rewrite presumed an attachment existed. The judges did not flag that assumption. Neither case was removed. / Une réponse bien notée présuppose un système d’exploitation. Une réécriture suppose à tort une pièce jointe, sans alerte des évaluateurs. Les deux cas restent comptés.

## Earlier experiments / Historique des essais internes

## 15.1.2 · What was tested / Périmètre du test

**15.1.1 was evaluated blind; 15.1.2 was not.** A follow-up check flagged a transfer of work back to the author, an unnecessary test message and a hypothetical replacement. The three known cases were checked again on 15.1.2. These are regression tests. Scores below belong only to 15.1.1, with no attempt to extrapolate them to this patch.

**Seule la 15.1.1 a été évaluée à l’aveugle dans cet essai.** La 15.1.2 ajoute des contrôles contre un renvoi de travail à l’auteur, un message de test superflu et un scénario de remplacement inventé. Les trois demandes connues ont été rejouées sur la 15.1.2, hors classement. On ne lui attribue pas le score de la 15.1.1.

12 new inputs recorded before any click, not audio. Four short, four medium, four long. Five third-party prompt adaptations (the mod wraps Be Ambitious), a previous build, the candidate and a no-click baseline. Same model and instructions as the earlier trial below, no browsing, no files, no thread. Kimi and Qwen judged in opposite orders, separately for usefulness and fidelity. 96 distinct answers; 48 blind readings. No user text is included.

Douze autres demandes, texte antérieur au clic, pas le son. Quatre de chaque longueur. Même modèle et même protocole que pour la 14.1.1, sans Internet, pièces ni fil. Kimi et Qwen ont reçu les variantes en ordre inverse, sans les noms. Les cinq adaptations ne sont pas cinq applications exécutées de bout en bout. 96 réponses distinctes et 48 lectures en aveugle, sur la réponse et la fidélité séparément. Aucun texte privé n’est inclus.

### 15.1.1 · Observations

**No-click comparison / Comparaison avant clic :** 4 wins / gains, 4 ties / égalités, 4 losses / pertes. Δ +0.062/10. These are answer scores, not a rating of the author or dictation software. / La note porte sur la réponse, pas sur la personne ni le logiciel de dictée.

Each W/T/L count is for 15.1.1 versus the named alternative. / Chaque ligne donne les gains, égalités et pertes de la 15.1.1 face au procédé cité.

| Prompt | Mean / Moyenne | W / G | T / É | L / P |
|---|---:|---:|---:|---:|
| Vernier 15.1.1 | 8.583 | — | — | — |
| Vernier 11.2.2 | 8.458 | 3 | 8 | 1 |
| Prompt Master | 6.771 | 8 | 0 | 4 |
| Prompt Optimizer | 7.146 | 8 | 1 | 3 |
| Sharpen | 6.458 | 10 | 1 | 1 |
| Be Ambitious | 6.542 | 10 | 2 | 0 |
| Master Prompt Mod | 5.750 | 11 | 1 | 0 |

**The bar was not met. / Pas de victoire nette.** The preregistered rule below was kept. / Les conditions chiffrées ci-dessous n’ont pas été modifiées.

## 15.0.0 · Development only / Développement uniquement

**Not recommended as an upgrade.** Two models assessed anonymized answers on 12 requests already seen during development. Compared with the unedited input: 5 wins, no ties, 7 losses. Compared with 11.2.2: 6 wins, 2 ties, 4 losses, but a lower average rating. The rewrite could turn a suggestion into an instruction to act, or a date into a new deadline. Version 15.0.1 addresses two scope errors on these same inputs. It has not been evaluated on new requests.

**Remplacement déconseillé.** Deux modèles ont évalué les réponses anonymisées sur 12 demandes déjà connues. Face au texte avant clic : 5 gains, aucune égalité, 7 pertes. Face à la 11.2.2 : 6 gains, 2 égalités, 4 pertes, mais une moyenne inférieure. La réécriture pouvait transformer une suggestion en ordre ou une date en échéance. La 15.0.1 corrige deux erreurs de portée sur ces mêmes cas ; elle n’a pas été évaluée sur de nouveaux textes.

No new holdout comparison against the five external methods. Do not combine scores across runs. / Pas de nouvelle comparaison indépendante aux cinq méthodes externes. Ne pas mélanger les notes entre les essais.

## 14.1.1 · Earlier blind comparison / Comparatif antérieur à l’aveugle

**14.1.1 · Experimental. The release threshold was not met.** A better-looking prompt and a passing test suite do not establish that the answer improves. The comparison below is descriptive, not a ranking of full products.

**14.1.1 · Expérimentale. Le seuil de remplacement n’est pas franchi.** Un prompt plus joli et des tests techniques réussis ne prouvent pas que la réponse s’améliore. Ce test ne classe pas des applications entières.

[English overview](README.md) · [Accueil en français](README.fr.md) · [Fictional example](FIELD-NOTES.md) · [Exemple fictif](FIELD-NOTES.fr.md)

## Observed answers / Réponses observées

Each row shows the mean answer score, then **14.1.1's wins, ties and losses against that row**. Same 12 inputs for all rows. / Moyenne de la réponse, puis **gains, égalités et pertes de la 14.1.1 contre la ligne**. Les mêmes 12 textes pour chaque ligne.

| Method / Méthode | /10 | W · G | T · É | L · P |
|---|---:|---:|---:|---:|
| Original | 8.35 | 3 | 5 | 4 |
| Vernier 11.2.2 | 8.06 | 4 | 1 | 7 |
| [Prompt Master](https://github.com/nidhinjs/prompt-master/tree/b9f82f6173b93bc6a2663c131262aa49150ca045) | 7.06 | 6 | 4 | 2 |
| [Sharpen](https://github.com/tuancookiez-hub/hermes-enhance-prompt/tree/41f4d4d9b3fda6ba11050091b1023069bfe74793) | 7.56 | 6 | 4 | 2 |
| [Prompt Optimizer](https://github.com/linshenkx/prompt-optimizer/tree/d8f8d6242be8f90c110f5d954a8dba522730a38f) | 8.02 | 1 | 7 | 4 |
| [Be Ambitious](https://github.com/robonuggets/be-ambitious/tree/dc116a3ebd8cf772e4d0930626f67369bd60399d) | 8.04 | 3 | 5 | 4 |
| [Master Prompt Mod](https://github.com/ydarwish1/master-prompt-mod/tree/26f34f2654d2ac8e83dfd250f54e18f86aa21ece) | 7.48 | 6 | 2 | 4 |
| Vernier 14.1.1 | 8.10 | — | — | — |

12 × 8 = 96 entries / entrées · 95 distinct answers / réponses distinctes · 48 blind reviews / lectures anonymes.

**Reading the numbers / Lire les chiffres.** The 14.1.1 mean was slightly higher than the five one-click adaptations, yet it cleared none of the seven head-to-head thresholds. One large gain can mask several smaller losses. A reviewer also confirmed an instance where a question became an unsupported premise. / La moyenne de la 14.1.1 dépassait légèrement celles des cinq adaptations, mais elle n’a franchi aucun des sept seuils de comparaison. Un gros gain peut masquer plusieurs petites pertes. La relecture a aussi confirmé qu’une question était devenue une affirmation non étayée.

## Protocol

- Four short, four medium and four longer French transcripts before rewriting, kept out of development. No audio, account data or transcripts in this repository. Only the aggregate is shared. The private run cannot be reproduced from these files.
- DeepSeek V4.1 Flash, high reasoning, through Command Code. Each rewrite and each final answer ran in a separate call without prior messages, browser, files or tools. Identical prompts reused their answer; an unchanged draft was not counted as an improvement. The test did not measure execution in a live desktop session.
- One-click adaptations of the linked instructions: Prompt Master with patterns; default Sharpen; Professional Optimization from Prompt Optimizer; Be Ambitious alone and with the Master Prompt Mod wrapper. Those last two are related. These are not their full interfaces, native models or interactive workflows.
- Kimi K3.2 Flash and Qwen 3.8 Flash saw the initial request and anonymous answers in opposite orders. Half-point scores: intent 3, accuracy 3, usable result 3, clarity 1. Separate checks compared intent against the rewrites. The judges are models, not people. Small sample, one answer per distinct prompt, no universal claim.
- Pre-set gate against **each** alternative: mean gain of at least 0.6/10, at least 8 wins and at most 2 losses; average advantage with each judge and no confirmed major change of intent. Differences below half a point count as ties.

## Protocole

- Quatre textes courts, quatre moyens et quatre longs, issus de dictées françaises avant réécriture, tenus à l’écart du développement. Ni audio, ni données de compte, ni transcription dans le dépôt. Seuls les résultats agrégés sont partagés. Ces fichiers ne permettent pas de reproduire l’essai privé.
- DeepSeek V4.1 Flash en réflexion élevée via Command Code. Réécritures et réponses en appels séparés, sans échange antérieur, navigateur, fichier ni outil. Deux prompts identiques partagent la même réponse. Une dictée laissée intacte ne vaut pas un gain. L’essai ne mesure pas l’exécution sur un vrai bureau.
- Adaptations en un clic des instructions liées : Prompt Master avec ses motifs, Sharpen par défaut, gabarit professionnel de Prompt Optimizer, Be Ambitious seul ou avec Master Prompt Mod. Ces deux derniers sont apparentés. Ce ne sont ni les applications complètes ni leurs parcours interactifs.
- Kimi K3.2 Flash et Qwen 3.8 Flash ont reçu la demande initiale et les réponses anonymes dans des ordres opposés. Notation par demi-point : besoin 3, justesse 3, résultat utilisable 3, clarté 1. Le respect du sens a été évalué séparément. Deux modèles, pas un jury humain. Petit échantillon et une réponse par prompt distinct : on ne généralise pas.
- Seuil fixé avant le tirage face à **chaque** autre méthode : au moins 0,6/10 d’avance moyenne, au moins 8 gains, au plus 2 pertes, avance moyenne chez chaque juge et aucune déformation majeure confirmée. Un écart inférieur à un demi-point vaut égalité.

## Contribute / Participer

Try a **fictional** pair: keep the wording, change just one fact so the correct answer must flip, and compare the answers without labels. Never submit user transcripts. See [Contributing](CONTRIBUTING.md).

Essaie une paire **inventée** : garde la formulation, change un seul fait qui doit inverser la réponse, puis compare les réponses sans étiquette. Ne partage jamais de dictée réelle. Voir [Contribuer](CONTRIBUTING.fr.md).
