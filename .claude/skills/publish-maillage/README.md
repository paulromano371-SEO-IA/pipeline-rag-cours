# /publish-maillage

Pose sur WordPress les liens internes proposés par `/maillage` dans un article déjà en ligne.

## À quoi ça sert

- Elle insère dans l'article en ligne les liens du rapport de `/maillage`, sur les ancres prévues.
- Elle ne devine jamais : si l'ancre est introuvable ou si le contexte ne correspond pas, le lien est ignoré et le motif est signalé.
- Elle ne pose jamais plus d'un lien par page cible, donc la relancer ne crée pas de doublon.
- Elle sauvegarde le contenu d'origine avant toute écriture, et ne change pas le statut de l'article.
- Elle n'insère jamais de lien dans un lien existant, un titre, un bloc de code, une légende d'image ou une formule.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/publish-maillage` | Affiche la liste numérotée des articles dont le maillage est prêt à être posé, avec leur nombre de liens. Tu réponds par un numéro ou par `ALL`. |
| `/publish-maillage <slug>` | Prépare la pose pour cet article : d'abord une simulation, puis la pose réelle après ta confirmation. |
| `/publish-maillage --all` (ou réponse `ALL`) | Traite tous les articles de la liste, un par un, dans l'ordre, sans simulation ni confirmation. |
| `/publish-maillage publiable` | Affiche la même liste, limitée aux articles déjà en ligne qui ont au moins un lien. |

Un article est dans la liste s'il a un rapport de maillage, s'il est publié sur WordPress (brouillon ou en ligne) et si aucun lien n'a encore été posé.

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Liste | La commande liste les articles dont le maillage peut être posé. | Une liste numérotée. |
| 1. Simulation | Elle lit l'article en ligne et affiche, sans rien écrire, chaque lien qui serait posé avec son contexte, les liens ignorés et leur motif. | Un aperçu à relire avec toi. |
| 2. Confirmation | Tu valide l'aperçu. Sans ton feu vert, rien n'est posé. | Ton accord. |
| 3. Sauvegarde | Elle copie le contenu d'origine de l'article. | Une sauvegarde au format HTML. |
| 4. Pose des liens | Elle cherche chaque ancre dans le texte visible de l'article et y insère un lien relatif. | L'article mis à jour sur WordPress. |
| 5. Vérification | Elle relit le contenu enregistré par WordPress pour vérifier que chaque lien y est. | Un contrôle OK, ou un avertissement. |
| 6. Suivi | Elle écrit la trace de pose et met l'index à jour : « Liens publiés » passe à Oui. | La trace et l'index à jour. |

## Où trouver le résultat

```
rag_data/maillage/
├── INDEX.md                 colonne « Liens publiés » à Oui
├── published/<slug>.json    trace : liens posés ou ignorés, avec motif, et sauvegarde associée
└── backup/                  contenu d'origine de chaque article avant la pose
```

Les liens eux-mêmes se trouvent dans l'article sur WordPress.

## Si une étape échoue

En cas d'erreur HTTP, la commande affiche la réponse de WordPress et s'arrête, sans relancer aveuglément : le problème est à diagnostiquer avec toi, et avec `--all` la boucle s'arrête aussi. Si un article n'a aucun lien à poser ou n'est pas en ligne, il est simplement refusé et la commande passe au suivant. Pour annuler une pose, il suffit de recoller dans l'éditeur du post (mode HTML) le contenu du fichier de sauvegarde.

## À savoir

- Pour un seul article, la simulation est toujours faite en premier : l'article en ligne n'est modifié qu'après ton accord.
- Avec `--all`, il n'y a ni simulation ni confirmation : chaque article reçoit un récapitulatif (liens posés, liens ignorés, trace, vérification).
- Un article dont le rapport propose 0 lien apparaît dans la liste, mais il est refusé à la pose.
- Les mises en forme qui entourent seulement l'ancre sont retirées pour que tous les liens aient le même rendu.
- Les identifiants WordPress sont ceux de `/publish-content` : s'ils manquent, la commande explique quoi renseigner.
