# Démonstrations

[English](README.md) · **Français**

Les deux utilisent une **réponse du modèle écrite à la main** sur une dictée inventée. Elles montrent le comportement du code, jamais la qualité du modèle.

## Démo texte : rien à installer, aucune clé

```bash
python3 -B demo/demo.py
```

Lance le code Python du module avec le réseau bloqué. Dans l'ordre : la dictée, ce qui partirait (le code du portail est remplacé par un repère), la réponse simulée, le texte posé dans le champ, et ce que le contrôle a gardé ou rejeté.

## Démo visuelle : la vraie interface sur le banc d'essai

Demande Node, Google Chrome et les paquets de développement listés dans [Contribuer](../CONTRIBUTING.fr.md#tests). `ffmpeg` est facultatif, pour le GIF.

```bash
node demo/capture.mjs
```

Charge le vrai `desktop/plugin.js` dans l'hôte factice des tests, tape la dictée, clique, puis clique sur **Original**, et s'arrête en erreur si le texte ne correspond pas ou si quelque chose a été envoyé. Sortie : `demo/captures/`. La bannière de chaque image dit que c'est un banc : garde-la.
