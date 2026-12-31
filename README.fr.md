# Prompt Vernier

[English](README.md) · **Français**

**Un clic pour préciser ta demande dans Hermès, sans l’envoyer.** Dicte, clique sur **✨ Améliorer**, puis compare avec **Original**. Tu peux reprendre la version améliorée ou retoucher le texte avant de l’envoyer.

`1.1.1` · Hermès Desktop sur Mac · Interface française · Command Code GOAT pour la réécriture · Démo locale sans clé

**Nouveau : des repères locaux, à ton choix.** Associe par exemple « poterie » à « public débutant » et « lecture sur papier ». Après la réécriture, le bouton ajoute ces repères au brouillon et affiche **🧠 Mémoire**. Rien n’est prérempli. [Configurer la mémoire](INSTALLATION.fr.md#memoire).

**Évaluation de la 1.0.0 uniquement.** [Voir les résultats et les limites](EVALUATION.md).

**Ce qui change en pratique**

> **Avant** : Propose-moi des palettes pour le salon. Pour la maquette de la bibliothèque, tu peux changer le bois.
>
> **Après** : Propose-moi des palettes pour le salon : fais ressortir ce qui les distingue concrètement pour m’aider à me décider. Un même éclairage et un même cadrage évitent de confondre l’effet des couleurs avec celui de la lumière. Pour la maquette de la bibliothèque, tu peux changer le bois.

Le bouton ajoute un moyen de comparer les couleurs. L’autorisation de changer le bois s’applique uniquement à la maquette. [Exemple fictif, résultat réel](FIELD-NOTES.fr.md). Une nuance peut encore changer : [mesures et limites](EVALUATION.md).

[Rejouer les contre-exemples](#essai-local) · [Sorties réelles et limites](FIELD-NOTES.fr.md) · [Installer ou revenir en arrière](INSTALLATION.fr.md) · [Contribuer](CONTRIBUTING.fr.md)

![Démo sur banc : dictée, réflexion, texte réécrit, puis retour à l'original](demo/captures/demo.gif)

<sub>Banc d'essai, pas une capture de l'application : le vrai code de l'interface dans un hôte factice, avec une réponse du modèle écrite à la main. [Comment c'est fabriqué](demo/README.fr.md).</sub>

## Essayer le code en une commande, sans clé

```bash
python3 -B demo/demo.py
```

Rien à installer, aucun réseau, aucun compte. Tu vois ce qui partirait, le code du portail gardé sur ton Mac, et une action inventée rejetée par le contrôle. La réponse du modèle est simulée : cette démo ne dit rien de la qualité des réécritures.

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
