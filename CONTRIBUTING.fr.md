# Contribuer

[English](CONTRIBUTING.md) · **Français**

Issues et pull requests bienvenues, en français ou en anglais. Première fois ? Va à [ta première contribution](#premiere-contribution).

## D'abord, protège-toi

- **Ne publie jamais** une vraie dictée, une conversation, une clé, ton `.env`, le journal ou une capture de ton application. Reconstitue le problème avec des noms et des valeurs inventés.
- L'historique Git est public et difficile à effacer. Vérifie le nom et l'adresse de tes commits ; GitHub propose une adresse privée `noreply`.
- **Licence :** les contributions originales sont proposées sous [AGPL-3.0-only](LICENSE). Les sources tierces gardent [leurs avis et licences](CREDITS.md).
- Ne propose que ce que tu as le droit de partager, et nomme toute source à laquelle tu empruntes.

## Par où commencer

- Une dictée inventée mal réécrite, ou une phrase normale qui déclenche une alerte à tort.
- Un secret ou une référence privée non masqués, avec une fausse valeur.
- Une étape d'installation peu claire, ou une mise à jour d'Hermès qui casse le bouton.
- Réduire ce qui est envoyé sur les blocs de code, pièces jointes et liens.
- Essayer deux conversations côte à côte : la seconde ne doit pas défiler ni perdre sa sélection quand la première reçoit une réponse.
- Vérifier l'accessibilité : clavier, fenêtre étroite, thème clair.

Pour tout changement de comportement, ouvre une issue avant la pull request. Aucune fusion n'est promise.

## Règles à garder

- Un seul bouton : les angles morts sont traités dans le texte.
- Aucune requête au modèle sans action. Après le clic, surveille uniquement le brouillon concerné avec le SDK.
- L'original reste récupérable mot pour mot.
- Ni le bouton ni `/ameliorer` n'envoient quoi que ce soit dans la conversation.
- La référence vérifiée n'inclut que Command Code GOAT. Tout autre moteur se discute d'abord dans une issue. Jamais deux appels à la fois, jamais de secours caché.
- Un doute se signale ; seul un défaut certain bloque.
- Toute phrase empruntée se déclare dans `ameliorer-brouillon/SOURCES.md`.
- Une nouvelle méthode de réécriture se compare à la **dictée brute**, à l'aveugle, sur des cas inventés jamais vus, avec la règle de décision écrite avant l'essai. Un prompt plus joli n'est pas un résultat.

<a id="premiere-contribution"></a>
## Ta première contribution : un cas inventé

Il faut Git et Python 3.9 ou plus. Ni clé, ni abonnement, ni application, rien à installer. Rien ne part vers un modèle.

**1. Pars d'une copie propre.** Fais un fork du dépôt sur GitHub, clone ton fork, puis dans son dossier :

```bash
git switch -c case/affiche
python3 -B demo/intent.py
```

La dernière ligne commence par `OK:`.

**2. Invente une dictée, l'attendu et un contre-exemple proche.**

| Champ | Phrase |
| --- | --- |
| `draft` : la dictée | `Si je valide, publie l’affiche de la chorale.` |
| `keep` : attendu | `Publie l’affiche de la chorale seulement si je valide.` |
| `reject` : non attendu | `Publie l’affiche de la chorale. Si je valide, fais-le.` |

Les mots changent à peine, mais la dernière donne l'ordre avant la condition.

**3. Ajoute le cas.** Dans [examples/intent.json](examples/intent.json), mets une virgule après la dernière `}`, puis colle ce bloc avant le `]` final :

```json
  {
    "id": "affiche",
    "check": "agency",
    "draft": "Si je valide, publie l’affiche de la chorale.",
    "keep": "Publie l’affiche de la chorale seulement si je valide.",
    "reject": "Publie l’affiche de la chorale. Si je valide, fais-le."
  }
```

Relance `python3 -B demo/intent.py`. Tu vois `✓` devant `keep`, `⚠` devant `reject` (l'alerte attendue), et une paire de plus sur la ligne `OK:`.

**4. Vérifie que ton cas peut échouer.** Recopie un instant la phrase `keep` dans `reject` et relance. La commande doit s'arrêter sur `Unexpected result: affiche / reject`. Remets le `reject` d'origine.

**5. Envoie-le.** Contrôle tout le projet, relis ton changement, puis n'enregistre que ce fichier :

```bash
python3 -B scripts/check.py
git diff
git add examples/intent.json
git commit -m "Test: approval comes before publishing"
git push -u origin case/affiche
```

Ouvre la pull request depuis ton fork et remplis le modèle. Un cas qui passe et protège un comportement ne demande pas d'issue préalable. Pour une vraie contribution, choisis tes propres phrases et un autre `id` si `affiche` existe déjà.

### Quand ton propre cas ne réagit pas comme prévu

`check` dit quoi chercher : `agency` (une décision ou une condition perdue, ou une recherche qu'on te renvoie), `coverage` (un sujet oublié), `priority` (un sujet secondaire mis en avant) ou `batch` (un changement de méthode perdu).

| `demo/intent.py` répond | Ce que ça veut dire | Que faire |
| --- | --- | --- |
| `Unexpected result: … / keep` | Fausse alerte sur une version fidèle | Ouvrir une issue **Réécriture ratée** avec tes trois phrases |
| `Unexpected result: … / reject` | La trahison passe inaperçue | Pareil |
| `…: detector not reached` | Ta dictée ne déclenche pas `priority` ou `batch` | Compare avec le cas existant de ce type |

Ne change pas le résultat attendu pour que ça passe. Un cas qui échoue va dans l'issue ; la pull request arrive avec la correction et le cas ensemble. Ces contrôles jugent les phrases que tu as écrites, pas ce que produira un modèle : une mauvaise réécriture vue dans l'application mérite une issue même si le script la signale.

### Contre-exemples plus fins

Les tests du service contiennent d'autres paires. Une définition encore inconnue doit rester une question (`T142Sens`). Un accord précis ne supprime pas le prochain accord. Demander quels ateliers ouvrir et à quels horaires n'est pas demander les horaires seuls. Pour une nouvelle règle, ajoute un cas permis et un cas interdit, par exemple une permission réellement formulée ou une rectification orale qui remplace la première demande.

## Tests

Aucune clé nécessaire. Avant une pull request :

```bash
python3 -B scripts/check.py
```

La commande lance les tests et les exemples reproductibles du projet dans un environnement temporaire, à l'écart de ton profil Hermès. Si tu as touché à l'interface, lance aussi :

```bash
python3 -B scripts/check.py --ui
```

`--ui` ajoute le banc de l'interface (Chrome sans fenêtre, hôte factice). Node, Chrome et les paquets de développement doivent déjà être là : la commande n'installe rien et échoue s'ils manquent. Pour obtenir les paquets, dans ta copie seulement :

```bash
npm install --no-save esbuild playwright-core react react-dom nanostores @nanostores/react
```

Pour lancer une partie seule :

```bash
python3 -B demo/demo.py
python3 -B tests/test_install.py
node tests/barre.test.mjs
```

Les tests du service ont besoin du client HTTP du Python livré dans l'application Hermes Agent (`Contents/Resources/agent-payload/venv/bin/python`), même pour leur serveur de test local. Mets le chemin de ce fichier dans `HERMES_PY`, puis lance `"$HERMES_PY" -IB tests/test_service.py`. Ajoute un nom de classe, comme `T142Sens` ou `T15Contraste`, pour ne lancer que ce groupe.

Avec `node tests/barre.test.mjs`, les variables `MODULES`, `CHROME`, `PLUGIN` et `CAPTURES` désignent d'autres emplacements. `SOURCES` et `OPTIMIZER_ORIGINAL` permettent à `test_service.py` de comparer les textes empruntés à des copies locales des projets d'origine.

## Pull request

Un seul sujet, assez petit pour être relu. Dis ce qui n'allait pas, ce qui change, ce que tu as lancé et ce que tu n'as pas vérifié.
