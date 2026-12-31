# Contribuer

[English](CONTRIBUTING.md) · **Français**

Issues et pull requests bienvenues, en français ou en anglais.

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

## Une première contribution en trois minutes

1. Lance `python3 -B demo/intent.py` sans clé ni abonnement.
2. Dans [intent.json](examples/intent.json), copie un bloc et donne-lui un `id` unique. `check` choisit l’erreur recherchée : `priority` pour un sujet secondaire, `batch` pour le procédé, `coverage` pour un sujet oublié, `agency` pour une décision disparue ou une recherche déléguée à tort. Écris un `draft` fictif en français, une variante `keep` fidèle et une variante `reject` qui trahit une seule chose.
3. Relance la commande. Si ton cas échoue, l’échec est utile : communique les trois phrases inventées et ce que le contrôle aurait dû voir. N’affaiblis pas l’attente pour le faire passer. Une correction doit garder les cas déjà présents.

### Ton premier test : garder une condition

Le cas `condition` est prêt à modifier. Dans une copie, remplace la phrase `reject` par `keep` : le test doit échouer sur `condition / reject`. Rétablis le cas : les douze contrôles doivent passer. Pour tester une nouvelle règle, invente une condition dans laquelle l’ordre est permis et une autre dans laquelle il ne l’est pas. Propose les deux. Une phrase authentique, même partiellement masquée, n’est pas un exemple de test.

```bash
"/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python" -IB tests/test_service.py T15Contraste
```

Utilise le Python fourni avec Hermès : son client HTTP est requis même pour ce serveur de test local. Aucun compte n’est utilisé. Vérifie le sens avant les mots : oublier un préalable n’est pas réparé en l’ajoutant à la fin si la première ligne reste un ordre sans condition.

## Trois contre-exemples utiles

Pour reproduire une perte de sens, lance les tests du service avec `T142Sens` en dernier argument. Une définition encore inconnue doit rester une question. Un accord précis ne supprime pas le prochain accord. Demander quels ateliers ouvrir et à quels horaires n’est pas demander les horaires seuls. Ajoute aussi une variante qui doit passer : par exemple une hypothèse explicite, une permission réellement formulée ou une rectification orale qui annule la première demande.

## Tests

Aucune clé nécessaire. Lance ce qui correspond à ton changement, et dis ce que tu as lancé.

```bash
python3 -B demo/demo.py
python3 -B tests/test_install.py
"/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python" -IB tests/test_service.py
```

Banc de l'interface (Chrome sans fenêtre, hôte factice). Les paquets viennent de npm, dans ta copie seulement :

```bash
npm install --no-save esbuild playwright-core react react-dom nanostores @nanostores/react
node tests/barre.test.mjs
```

`MODULES`, `CHROME`, `PLUGIN` et `CAPTURES` désignent d'autres emplacements. `SOURCES` et `OPTIMIZER_ORIGINAL` permettent à `test_service.py` de comparer les textes empruntés à des copies locales des projets d'origine.

## Pull request

Un seul sujet, assez petit pour être relu. Dis ce qui n'allait pas, ce qui change, ce que tu as lancé et ce que tu n'as pas vérifié.
