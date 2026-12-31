# Made-up examples to try

**English** · [Français](README.fr.md)

The interface and the detection are French, so the drafts are too. All are invented. Paste one, click, and check the last column. **No expected output is given:** the model's wording varies.

| Draft | What it exercises | Check |
| --- | --- | --- |
| `Comment progresser aux échecs ?` | Short open idea: fuller brief | The request is developed, not answered |
| `Quel est le meilleur vélo pour aller au travail ?` | Open choice | No budget or distance is invented |
| `faut écrire à la mairie pour la salle des fêtes le samedi 14, on est 40, et je ne veux pas payer de caution avant leur réponse` | Detailed draft with a refusal | 14, 40 and the refusal are still there |
| `Note pour moi : le mot de passe du wifi de la salle c'est Tournesol-42, rappelle-moi de le changer après la fête` | Masked secret | The value comes back unchanged |
| `Écris un modèle de relance avec {{prenom}} et {{date}} pour les inscrits à la brocante` | Template slots | Both slots come back as written |
| `/goal préparer le programme de la brocante avec les horaires des exposants` | Command prefix | `/goal` stays at the start |
| `Compare le train et la voiture pour aller au mariage de samedi, sans trancher` | Reserved decision | No winner is chosen for you |
| `Corrige juste l'orthographe : nous somme prêt pour l'ouverture` | Narrow task | No expert role is added |

After each, click **Original**: the draft must return word for word. A failed check is worth [an issue](../CONTRIBUTING.md).
