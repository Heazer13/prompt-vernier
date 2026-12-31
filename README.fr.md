# Prompt Vernier

[English](README.md) · **Français**

**Un clic transforme une dictée en consignes de travail, sans envoyer le message.** Pour une idée ouverte, le bouton fait préciser comment obtenir et vérifier le résultat. Pour une recopie, il garde le texte. Clique sur **✨ Améliorer**, puis compare avec **Original**.

`1.3.0` · Hermès Desktop sur Mac · Interface française · Command Code GOAT pour la réécriture · Démo locale sans clé

**[Installer](INSTALLATION.fr.md) · [Vérifier la pose](INSTALLATION.fr.md#diagnostic-local-sans-clé) · [Comparer deux textes hors ligne](#comparer-deux-prompts-même-sans-hermès)**

### Un exemple réel sur une demande inventée

> **Avant** : Aide-moi à concevoir un atelier pour apprendre à reconnaître le chant des oiseaux.
>
> **Extrait après un clic** : Fais distinguer à l’aveugle deux sons proches ; isole le détail qui les départage ; puis change l’individu ou le bruit de fond pour vérifier que mon oreille ne mémorise pas le fichier.

Le prompt demande aussi les consignes à dire, les extraits sonores à préparer et un piège qui oblige à distinguer deux chants proches. [Lire le résultat intégral et repérer ce qui va trop loin](FIELD-NOTES.fr.md#atelier).

**Sur dix nouvelles demandes, Vernier se situe à 0,15 point de la meilleure référence pour les prompts.** Sur les neuf dossiers complets, les réponses obtenues avec Vernier ont été moins bien notées en moyenne que celles obtenues sans réécriture. La variante expérimentale, encore moins bonne sur les réponses, n’est pas livrée. [Mesures, échecs et limites](EVALUATION.md).

**Des repères locaux, à ton choix.** Associe par exemple « poterie » à « public débutant » et « lecture sur papier ». Après la réécriture, le bouton ajoute ces repères au brouillon et affiche **🧠 Mémoire**. Rien n’est prérempli. [Configurer la mémoire](INSTALLATION.fr.md#memoire).

[Rejouer les contre-exemples](#essai-local) · [Sorties réelles et limites](FIELD-NOTES.fr.md) · [Installer ou revenir en arrière](INSTALLATION.fr.md) · [Contribuer](CONTRIBUTING.fr.md)

![Démo sur banc : dictée, réflexion, texte réécrit, puis retour à l'original](demo/captures/demo.gif)

<sub>Banc d'essai, pas une capture de l'application : le vrai code de l'interface dans un hôte factice, avec une réponse du modèle écrite à la main. [Comment c'est fabriqué](demo/README.fr.md).</sub>

## Essayer le code en une commande, sans clé

```bash
python3 -B demo/demo.py
```

Rien à installer, aucun réseau, aucun compte. Tu vois ce qui partirait, le code du portail gardé sur ton Mac, et une action inventée rejetée par le contrôle. La réponse du modèle est simulée : cette démo ne dit rien de la qualité des réécritures.

## Comparer deux prompts, même sans Hermès

```bash
python3 -IB scripts/compare.py --example
```

Dans le mode `--example`, les lignes `keep` et `reject` doivent respectivement ne rien signaler et signaler la condition. Un code `0` indique que la démonstration a détecté la différence attendue.

« Envoie le programme **si tu peux** » devient parfois « **Envoie le programme.** Si possible, fais-le. » La condition est toujours là, mais l’ordre n’attend plus. Sur cette paire, le comparateur signale la condition (`scope` en JSON) : il faut relire qui peut agir et à quelle condition.

Pour essayer ta propre paire, enregistre deux textes français dans un fichier JSON **hors du dépôt** :

```json
{"draft":"Le devis est de 48 euros.","rewrite":"Le devis est de 84 euros."}
```

```bash
python3 -IB scripts/compare.py --json < ../paire.json
```

Dans le mode `--json`, l’exemple du devis ci-dessus doit afficher `missing` et `added` : le 48 a disparu et le 84 est nouveau.

Le programme lit l’entrée standard. Il ne contacte aucun service et renvoie des catégories, pas tes textes. Codes de sortie : `1` si un point est à relire, `0` si aucun signal n’est détecté, `2` si le contrôle ne peut pas aboutir. Maximum : 60 000 caractères par texte et 1 Mo de JSON. C’est une sélection des contrôles de Vernier, pas un jugement du modèle ni une garantie de fidélité. Pour signaler un défaut, invente un exemple équivalent.

## Essai local

```bash
python3 -B demo/intent.py
```

Six paires inventées : un sujet secondaire promu en ordre, une autre façon de faire confondue avec un arrêt, un sujet oublié, une décision effacée, une recherche renvoyée à la personne et un envoi détaché de sa condition. Pour chaque paire, le code teste une variante à garder et une à signaler. **Pas de réseau, pas de modèle, pas de clé.** Ajoute ton cas dans [les exemples](examples/intent.json), puis relance la commande.

## Ce que fait un clic

- Tu déclenches la réécriture. Ensuite le module suit le brouillon concerné pour protéger tes retouches. Il n’envoie rien dans la conversation.
- Les sujets d’une longue dictée sont séparés. Une idée ouverte devient une demande de spécialiste. Une action précise doit rester précise.
- Une recherche doit apporter des résultats, pas te réclamer la liste que tu souhaites obtenir. Pour un choix, le bouton cherche ce qui ferait changer la décision.
- Il vérifie notamment les actions ajoutées, les décisions personnelles, les conditions, les changements de personne et les nombres. Le contrôle reste imparfait.
- En cas d'échec, ou si tu as modifié le texte entre-temps, ton texte reste.

Raccourci : `⌘⇧E`. Sans le bouton : `/ameliorer ta demande`.

## Avant d'installer

- Il faut Hermès Desktop sur Mac, en **français**, et un abonnement **Command Code GOAT** avec sa clé et l’accès à DeepSeek V4.1 Flash (réflexion élevée). Cette édition n'inclut aucun autre moteur.
- Au clic, la dictée préparée et jusqu'à trois échanges récents raccourcis partent chez Command Code. Le masquage est partiel : [ce qui quitte ton Mac](LIMITS.fr.md#ce-qui-quitte-ton-mac).
- Un prompt réécrit ne prouve pas une meilleure réponse. Relis avant d'envoyer.

**[Installer, vérifier, revenir en arrière](INSTALLATION.fr.md)** · [Exemples à essayer](examples/README.fr.md) · [Limites](LIMITS.fr.md)

## Participer

Une phrase inventée qui se réécrit mal est déjà un signalement utile. Une étape d'installation confuse aussi, comme un format de secret non masqué ou un test pour un cas oublié.

[Contribuer](CONTRIBUTING.fr.md) · [Règles de conduite](CODE_OF_CONDUCT.fr.md) · [Sécurité](SECURITY.fr.md)

## Sources et licences

La méthode s'appuie sur des travaux publiés par d'autres, dont des gabarits de Prompt Optimizer sous **AGPL-3.0-only**. Voir la [carte des sources et licences](CREDITS.md). Le code propre à Prompt Vernier est proposé sous [AGPL-3.0-only](LICENSE).
