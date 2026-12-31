# Ce que chaque source fait réellement ici · What each source actually does here

## 1.3.0 · De la demande au résultat / From the draft to the deliverable

`contraste.construire` combine les extraits ci-dessous et des consignes propres à l’usage. `strategies.repere` peut ajouter une piste : sur quoi travailler, quel geste faire demander et quel signe permet de juger le résultat. `routage.decider` distingue le travail demandé des éléments qui doivent rester intacts. `densite.signal` aide à repérer une réponse passe-partout, sans noter la qualité de fond. Les demandes ouvertes ne sont plus limitées à une fraction de la longueur d’origine. Les vérifications restent imparfaites.

These are instructions for one rewriting engine, not five applications running in parallel. Depending on the task, the assembly step can use a domain cue, a constraint on exact text or instructions for rewriting a draft that contains several requests. A signal for generic filler can trigger a retry; it is not a quality score. The table records the source passages. Later sections also describe historical experiments, not necessarily the route taken by a current click. See the [evaluation](../EVALUATION.md) for what was actually tested.

## Prototype 15.0.1 · Contraste / Contrast

Les vérifications de portée couvrent aussi deux formes de glissement : ordonner d’appliquer une idée quand on demande une proposition, ou attribuer la date de disparition d’un moyen à la réalisation du travail. Les formes non prévues peuvent encore passer ou déclencher une alerte à tort.

The scope checks also target proposals turned into implementation orders and dates of unavailability turned into delivery deadlines. These heuristics have both false positives and false negatives.

Les demandes courantes et les idées ouvertes passent dans `contraste.construire`. Cette voie repart du résultat à obtenir, pas de la mise en forme de la dictée. Elle prélève les 19 phrases du tableau dans `methode.txt` et des extraits des gabarits contrôlés de Prompt Optimizer. Au lieu d’envoyer tous les exemples historiques, elle choisit les repères liés à la situation, et le conseil métier si la demande est ouverte. Une réécriture, au plus une reprise. La voie exacte ou protégée et celle des demandes explicitement reportées restent spécifiques. La vérification d’une condition et de l’action liée reste une heuristique de français, pas un contrôle d’autorisation.

For ordinary drafts and open ideas, `contraste.construire` combines all 19 attributed sentences with selected parts of the pinned Prompt Optimizer templates. It targets the requested deliverable rather than reproducing the entire reference library. Literal and protected drafts and explicitly deferred requests retain their specific handling. The French condition check is a heuristic, not an authorization system.


Les quatre projets du tableau sont MIT. La cinquième source, Prompt Optimizer, est décrite séparément ci-dessous. Leurs avis complets sont dans [LICENCES-TIERCES.md](LICENCES-TIERCES.md), avec la version exacte de chacun. Aucun de leurs programmes n'est exécuté ni installé : leurs phrases ci-dessous sont recopiées mot pour mot dans `methode.txt`, la consigne historique des demandes détaillées. Pour les idées ouvertes, le module choisit les passages utiles au lieu de cumuler les contraintes. Le test `test_emprunts_actifs_dans_la_consigne` échoue si l'une d'elles disparaît, et la compare à l'amont si `SOURCES=<dossier des dépôts>` est donné.

| Source | Fichier d'origine | Phrase active dans la consigne | Étape | Rôle | Contrôle par le code |
| --- | --- | --- | --- | --- | --- |
| prompt-master | `SKILL.md` | “What MUST and MUST NOT happen, scope boundaries” | 1 | Relevé des demandes, refus, limites ; séparation faits / livrables / exceptions | `controle.limites_perdues`, `controle.disparus` |
| prompt-master | `SKILL.md` | “Emotional description ("it's broken") → extract the specific technical fault” | 1 | L’agacement devient le défaut raconté | consigne seule |
| hermes-enhance-prompt | `prompts.py` | “Carry over decisions and limits the user already gave that this request depends on.” | 2 | « ça », « la 2 » nommés d’après le fil | `fil_recent` (trois échanges au plus) |
| master-prompt-mod | `hooks/bar.ts` | “never invent a fact, file, tool or result” | 2 | Rien d’inventé, ni nom, ni outil, ni chiffre | `fusion._raison` (`nom`, `nombre`, `repere`) |
| master-prompt-mod | `hooks/bar.ts` | “stop after the rewritten prompt” | Entrée | Le modèle réécrit, il ne fait pas le travail | aucun outil dans l’appel ; `controle.repond` |
| be-ambitious | `SKILL.md` | “What's the goal beyond the goal?” | 3 | La première phrase porte l’effet voulu dans la vraie vie | consigne seule |
| be-ambitious | `SKILL.md` | “Replace the nouns with verbs.” | 3 | Le livrable devient ce qu’il doit faire | consigne seule |
| hermes-enhance-prompt | `prompts.py` | “What a top professional in this field would do here that the user did not ask for.” | 4 | Angle `metier` | `<ajout quoi="metier">` |
| hermes-enhance-prompt | `prompts.py` | “The rawest material they would start from instead of a summary” | 4 | Partir de la matière d’origine | `<ajout quoi="metier">` |
| be-ambitious | `SKILL.md` | “Do what the expert does, not how they talk.” | 4 | Le geste du métier, pas son vocabulaire ; regard du lecteur réel | `<ajout quoi="objection">`, `"piege"`, `"heurt"` |
| hermes-enhance-prompt | `prompts.py` | “Make the task deeper, not bigger.” | 5 | Tri des angles morts | `fusion.trier`, `plafond` |
| be-ambitious | `SKILL.md` | “If a suggestion makes the job larger without making it better, drop it.” | 5 | Zéro à quatre angles | `AJOUTS_MAX`, rejets `creux` et `repete` |
| hermes-enhance-prompt | `prompts.py` | “A task with one right answer, such as a bug fix, a rename or a question, stays narrow.” | 5 | Une panne ou une question reste étroite | consigne seule |
| master-prompt-mod | `hooks/bar.ts` | “Reply with the rewritten prompt alone, written the way the person would type it” | 6 | Sa voix, un seul texte | `controle.voix_inversee`, `fusion.lire` |
| prompt-master | `SKILL.md` | “every sentence load-bearing, no vague adjectives” | 6 | Aucune phrase creuse | rejet `creux` |
| be-ambitious | `SKILL.md` | “An outside judge decides if it worked.” | 7 | L’essai réel, vrai par construction | `<ajout quoi="preuve">` |
| hermes-enhance-prompt | `prompts.py` | “What check outside the agent and the user would show the result is right” | 7 | Même essai, sur les données de la personne | `<ajout quoi="preuve">` |
| be-ambitious | `SKILL.md` | “Ambition raises the standard, not the permissions.” | Ajout | Jamais une permission en plus | `controle.actes`, rejet `action` |
| prompt-master | `SKILL.md` | “Would this prompt produce the right output on the first attempt?” | Fin | Relecture avant de rendre | consigne seule |

Étapes : 1 tout relever, 2 situer, 3 le but derrière le but, 4 l'audit des angles morts, 5 trier, 6 écrire, 7 prouver.

Deux gestes de l'interface viennent aussi de ces projets : « un clic réécrit, un autre rend l'original » (hermes-enhance-prompt), et garder le brouillon si la réécriture échoue ou s'il a changé entre-temps (master-prompt-mod).

## Conflits tranchés

- Prompt Master pose jusqu'à trois questions et impose un format de sortie. Ici, aucune question : l'assistant a le dossier. Aucun format que la personne n'a pas demandé.
- Sharpen termine par « Assumed: … » et permet une liste « Decide: ». Ici, une supposition n'est jamais écrite comme un fait, et un doute reste un doute.
- Be Ambitious publie son plan avant le texte. Ici, l'audit reste silencieux et seul son résultat entre dans la phrase utile.
- Master Prompt Mod finit toujours par un juge extérieur. Ici, seulement pour ce qui se construit, se calcule ou se répare.
- Une idée ouverte justifie un rôle précis et le geste du métier. Un simple fait, un texte à transmettre ou une consigne détaillée ne déclenchent pas ce développement.

## Idées ouvertes : cinquième source et quatre méthodes

[Prompt Optimizer](https://github.com/linshenkx/prompt-optimizer/tree/d8f8d6242be8f90c110f5d954a8dba522730a38f) v2.19.4, AGPL-3.0-only. [Licence d’origine](prompt-optimizer/LICENSE.txt) et [fichiers avec empreintes](prompt-optimizer/sources.json). Les gabarits source sont du texte immuable et leur code ne s’exécute pas. Dans `optimizer.consigne`, la sélection utilise les formulations exactes du niveau professionnel (détails et objectifs), la version avec ou sans contexte (entrées, limites et résultat) et la réécriture contrôlée. La planification intervient sur un apprentissage ou un projet, l’itération sur « Refaire ».

Le même appel contient des phrases du tableau, extraites de `methode.txt` : but et vérification (Prompt Master), contexte et geste professionnel (Sharpen), ambition pertinente et contrôle extérieur (Be Ambitious), absence d’invention (Master Prompt Mod). Le routage, la forme « Tu es… » et les gestes propres au métier sont des choix locaux. Une idée ouverte reçoit les précisions directement dans le prompt. Il n’y a pas de comptage artificiel des angles ajoutés. Le journal garde l’empreinte de la consigne assemblée, sans la dictée.


## Longues dictées : les cinq sources dans le même appel

Une longue dictée à plusieurs sujets, ou une idée ouverte racontée en détail, reçoit `chantiers.txt`. Cette consigne reprend mot pour mot des phrases du tableau, venues des quatre projets MIT, et `chantiers.consigne` y insère les passages de Prompt Optimizer prélevés dans les gabarits vérifiés. Le test `test_les_cinq_sources_dans_le_meme_appel` le contrôle sur la consigne réellement envoyée. Le relevé des gestes de chacun, le regard de métier par chantier, la garde des acteurs et la remise des conditions sont des choix locaux.

**English.** Long multi-topic drafts use `chantiers.txt`, which quotes the four MIT projects verbatim and receives the integrity-checked Prompt Optimizer excerpts in the same call. Actor tracking and per-topic expert framing are original work.

## Conception originale

Le balisage des angles morts, leur contrôle un par un, la garde des `{{variables}}`, le relevé des corrections orales et des refus perdus ne viennent d'aucun de ces projets.

**English.** The four projects in the table are MIT-licensed. Prompt Optimizer is separately licensed under the AGPL-3.0-only. No third-party code runs here. Exact source passages from the table are used in the detailed route. The open-ended route selects excerpts from those four and the integrity-checked templates above. A test fails if one goes missing. Blind-spot tagging, per-item checks, `{{variables}}` protection and spoken-correction tracking are original work.

## 14.1 · Résultat utilisable / Usable result

Après l’assemblage, `portee.angle` privilégie au plus une piste qui sert le résultat (constat, panne, recherche, choix, création ou explication). Les demandes de texte exact et les passages protégés ne déclenchent pas ce complément. `gestes.personnel_perdu` et `portee.delegue` recherchent deux erreurs : effacer une décision d’achat explicite ou réclamer à l’auteur le résultat d’une recherche. Ces heuristiques ne garantissent pas la fidélité.

A single optional cue helps the writer focus on the requested result. Two local checks target dropped purchase decisions and returning a search task to the person who asked. They cannot catch every change of meaning.

## 15.1 · Intention et commande / Intent and command boundaries

La voie courante sélectionne le type d’aide (choix, panne, proposition, vérification, progrès futur ou actions liées). Une proposition n’autorise pas d’appliquer la réponse. La détection d’une pièce non demandée est ciblée, pas infaillible. Une longue demande ordinaire après `/goal` profite aussi du traitement des actions liées. Les commandes de contrôle restent dans le champ et ne partent pas au modèle. Aucune commande n’est envoyée par le bouton.

La révision suivante vérifie aussi les interdictions générales qui contredisent un droit local et certaines déclarations de situation sans source.

Un contrôle local repère aussi des demandes de preuve qui ajoutent un envoi ou un achat et certains scénarios de remplacement sans source. Une question sur un élément déjà produit demande de l’identifier, pas d’inventer son prochain usage.

The standard route also checks a limited number of invented first-person claims and unrequested blanket restrictions. It selects an intent before rewriting. A proposal does not authorize applying a change. The new extra-deliverable check is deliberately narrow. Long, unprotected `/goal` requests use the multi-task route. Control commands stay in the composer; the button never submits them.
