# Installer, vérifier, revenir en arrière

[English](INSTALLATION.md) · **Français**

## Il te faut

- Hermès Desktop sur Mac, déjà ouvert au moins une fois, avec l'interface en français.
- Un abonnement Command Code GOAT et sa clé. Vérifie chez Command Code les réglages de dépassement payant si tu veux plafonner la dépense.
- Ce dépôt sur ton Mac (téléchargé ou cloné), et un Terminal ouvert dans son dossier.

Le bouton parle au profil Hermès **par défaut**. Installe-le là.

Si `python3` demande d'installer des outils de développement, tu peux prendre à la place le Python livré avec Hermès :
`"/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python"`

## 1. Regarder d'abord

```bash
python3 -B scripts/install.py
```

N'écrit rien. Indique s'il s'agirait d'une pose ou d'une mise à jour, et où.

## 2. Installer

```bash
python3 -B scripts/install.py install --apply
hermes plugins validate ~/.hermes/plugins/ameliorer-brouillon
hermes -p default plugins enable ameliorer-brouillon
```

`validate` doit réussir. Si un contrôle échoue, n’active pas le module : vérifie la version d’Hermès et consulte les [limites](LIMITS.fr.md).

Un ancien dossier du même nom est déplacé dans `~/.hermes/backups/prompt-vernier/`, jamais supprimé.

## 3. Ajouter ta clé

Ouvre le fichier (`open -e ~/.hermes/.env`), ajoute cette ligne avec ta propre clé, enregistre :

```
COMMANDCODE_API_KEY=VOTRE_CLE_ICI
```

Si la ligne existe, ne la duplique pas. Si le fichier n’existe pas, crée-le en texte brut. Ne colle jamais la clé dans une issue, une conversation ou une capture.

## 4. Vérifier

1. Quitte Hermès (`⌘Q`) et rouvre-le.
2. Dans **Capacités › Plugins**, le module et son interface de bureau doivent être activés tous les deux.
3. Survole **✨ Améliorer** : l’aide doit indiquer **Prompt Vernier 1.1.1 · Command Code**.
4. Tape un texte inventé, clique sur **✨ Améliorer**, puis sur **Original** : ton texte doit revenir à l'identique.

| Tu vois | Fais ceci |
| --- | --- |
| Pas de bouton | Vérifie les deux interrupteurs dans Capacités › Plugins, puis rouvre Hermès |
| « Le moteur du bouton n’est pas chargé » | Rouvre Hermès ; vérifie que le module est activé dans le profil par défaut |
| « Command Code n’est plus connecté sur ce Mac » | Vérifie la ligne de la clé dans `~/.hermes/.env` |
| Une alerte sur une interface « posée à la main » | Déplace ailleurs `~/.hermes/desktop-plugins/ameliorer-brouillon`, puis rouvre Hermès |

## Mettre à jour

Récupère le dépôt plus récent et refais l'étape 2. La relancer sur les mêmes fichiers ne change rien.

## Revenir en arrière

```bash
hermes -p default plugins disable ameliorer-brouillon
python3 -B scripts/install.py restore            # regarder
python3 -B scripts/install.py restore --apply    # faire
```

Puis quitte et rouvre Hermès. `restore` défait la dernière pose du script : le dossier précédent revient, ou le module est retiré s'il n'y en avait pas. Relance-le pour remonter d'un cran. Si une ancienne version est revenue, réactive-la.

Ce qui est retiré reste dans `~/.hermes/backups/prompt-vernier/`. Le script ne touche jamais à `.env`, à ta configuration ni à tes conversations. Le journal sans texte du module (`~/.hermes/plugin-data/ameliorer-brouillon/`) et les dictées que l'interface garde dans le stockage local de l'application restent en place.

<a id="memoire"></a>
## Mémoire locale facultative

Le bouton fonctionne sans configuration. Pour essayer les repères, crée le dossier `~/.hermes/plugin-data/ameliorer-brouillon/` si nécessaire. Dans ce dossier, en dehors du dépôt, crée `memory.local.json` en UTF-8. Exemple fictif :

```json
{
  "poterie": {"public": "debutant", "support": "papier"},
  "recette": {"mesures": "metriques"}
}
```

Dans le profil par défaut (`~/.hermes`), saisis « Explique comment faire sécher la poterie. » puis clique sur **✨ Améliorer**. Après une réécriture acceptée, cherche **🧠 Mémoire** et la ligne « Repères mémoire : public débutant ; lecture sur papier. » Essaie **Original** pour retrouver ton texte. Ajoute « sans mémoire » à la dictée pour écarter les repères, la version précédente et les échanges récents lors de ce clic. Pour tout désactiver, remplace le contenu du fichier par `{}`.

- Un seul sujet doit correspondre, par mots entiers, sans distinction de casse ou d’accents. Jusqu’à 32 sujets (3 à 48 caractères), 8 Kio, deux repères par sujet. Pas de texte libre comme valeur.
- Valeurs : `public` → `debutant` ou `avance` ; `support` → `papier` ou `mobile` ; `mesures` → `metriques` ou `imperiales` ; `format` → `etapes` ou `tableau`.
- Le bouton relit le fichier à chaque clic admissible. Une consigne explicite peut écarter un repère. Pas de repère pour les commandes, les contenus protégés ou une configuration invalide. La détection reste imparfaite : relis le résultat.
- Ce fichier n’est ni fourni, ni installé, ni supprimé par la restauration. N’y mets pas de secret et ne le joins pas à un signalement. [Flux de données](LIMITS.fr.md).

## Sans le script

Copie `ameliorer-brouillon` dans `~/.hermes/plugins/`, puis reprends à `validate`. Si un dossier de ce nom existe, déplace-le d'abord **hors** de `~/.hermes/plugins/`. Pour revenir : désactive, retire le dossier et remets l'ancien.