# Limites

[English](LIMITS.md) · **Français**

## Repères locaux

Désactivés par défaut. Seul `memory.local.json` dans les données du module fournit des repères. Aucun carnet personnel ni service de mémoire n’est interrogé. Les repères sont ajoutés sur le Mac après la réponse du modèle, sans appel supplémentaire. Ils deviennent du texte ordinaire si tu envoies ou réutilises le brouillon. Une copie, une citation ou une réponse ultérieure peut les reprendre. « Sans mémoire » n’efface rien et ne masque pas ce que tu as déjà écrit dans le champ.

Pour une demande reconnue comme destinée à un tiers ou avec « sans mémoire », le module écarte aussi le fil récent et la réécriture précédente. La détection des destinataires n’est pas exhaustive. Si tu veux en être sûr, précise « sans mémoire » et ne remets pas ces éléments dans le brouillon.

## Ce qui quitte ton Mac

Seulement au clic (ou avec `/ameliorer`), vers Command Code GOAT :

- ta dictée, après préparation ;
- jusqu'à trois échanges récents de la conversation en cours, raccourcis ;
- une courte description de ce qui a été mis de côté. Un **bloc de code** est décrit avec ses premières lignes, une **pièce jointe** avec son nom ou son chemin, un **long lien** avec son début, une `{{variable}}` avec son nom.

Les mots de passe, clés et numéros bancaires qui suivent des formes connues sont masqués. Les autres non. Les noms, montants et adresses ne sont pas anonymisés. Ne clique pas sur un texte que tu n'enverrais pas à ce fournisseur.

Sur le Mac, un journal garde une ligne par clic sans ton texte, et l'interface garde les originaux récents pour qu'**Original** marche après un rechargement. Ce n'est pas une sauvegarde.

## Ce qui n'est pas établi

- Aucun gain général sur les réponses finales. Relis la réécriture avant d'envoyer.
- Les contrôles sont des heuristiques sur la forme. Certaines alertes sont inutiles, des oublis ou des ajouts passent.
- La reconnaissance des idées ouvertes repose sur des tournures françaises et reste imparfaite.

## Où ça marche

- Environnement cible : Hermès Desktop sur Mac, interface en français, Command Code GOAT. Aucun autre moteur, aucun secours : sans lui, le bouton ne réécrit rien.
- Un clic peut coûter deux appels au modèle quand le premier ne donne rien d'utilisable.
- Le résultat peut prendre plus d’une minute. Une réponse incomplète ou hors délai ne remplace jamais le brouillon. Une reconnexion peut rejoindre le travail en cours tant que le même service le conserve. Après un redémarrage, il n’existe pas de garantie de déduplication.
- Le brouillon se lit et s’écrit par `host.composer`, sans chercher l’éditeur par son balisage. `⌘Z` reste à l’application. Le retour en haut d’un texte long ne concerne que le champ au premier plan. Le banc utilise un hôte factice et ne valide pas ton application installée.
- Windows, Linux et mobile ne sont pas validés.
- Après une réécriture, utilise **Original** plutôt que de compter sur l'annulation du Mac.

## Quand tu changes de conversation

Le raccourci ne choisit pas un volet au hasard si le focus est ambigu. Les services distants ne sont pas pris en charge. Pendant une réécriture, un champ effacé peut proposer de récupérer la dictée. Dans les conversations sans identifiant, l’application ne distingue pas toujours un envoi d’un effacement : vérifie la proposition avant de la reprendre. Si tu as retouché le champ, puis choisi de remplacer ce texte manuellement, **Original** sert à récupérer la retouche remplacée.
