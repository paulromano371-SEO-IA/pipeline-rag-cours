# /modify-content

Modifie les blocs de code d'un article créé par `/create-content` : commentaires traduits en français, noms renommés en français et langage indiqué sur chaque bloc.

***Les codes sources ont été volontairement exclus du dépot github. Si vous souhaitez les obtenir, merci de me contacter à paulromano371@gmail.com et de m'expliquer l'objectif de votre projet :-)***

## À quoi ça sert

- Elle classe chaque bloc de code de l'article (python, fragment, REPL, Cypher, bash, JSON, YAML, prompt, sortie, texte, autre langage) et le traite selon son type.
- Elle traduit les commentaires, renomme en français les noms définis dans le code et traduit entièrement les prompts.
- Elle indique le langage sur les blocs qui n'en ont pas.
- Elle lit les illustrations pour protéger les expressions qui y sont visibles : elles ne sont jamais traduites ni renommées.
- Elle retouche le texte autour uniquement quand il décrit une modification du code, sans jamais mentionner que le code a été modifié.

## Comment la lancer

| Commande                           | Effet                                                                                                                                           |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `/modify-content`                  | Affiche la liste numérotée des articles à modifier, sans rien lancer.                                                                           |
| `/modify-content <slug ou numéro>` | Modifie cet article.                                                                                                                            |
| `/modify-content --all`            | Modifie tous les articles de la liste, un par un, dans l'ordre, puis affiche un tableau récapitulatif (modifié, inchangé ou échec à l'étape N). |
| `--force` (en plus)                | Refait une étape déjà faite.                                                                                                                    |

## Le déroulé, étape par étape

| Étape                           | Ce qui se passe                                                                                                           | Ce que ça produit                                                 |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| 0. Sélection                    | Elle transforme le numéro en slug et vérifie que l'article existe.                                                        | Le slug retenu.                                                   |
| 0b. Sauvegarde et illustrations | Elle sauvegarde l'article, puis lit chaque illustration pour relever les expressions visibles à protéger.                 | La sauvegarde de l'article et la liste des expressions protégées. |
| 1. Blocs de code                | Elle classe chaque bloc, puis le corrige : commentaires traduits, noms renommés, langage indiqué.                         | Les blocs modifiés.                                               |
| 2. Textes                       | Elle réécrit les phrases et légendes qui décrivent une modification du code, pour qu'elles correspondent au nouveau code. | Les textes à jour.                                                |
| 3. Validation                   | Elle assemble l'article candidat et le fait valider bloc par bloc. Un bloc refusé est retraité, jusqu'à 3 tours.          | Un article candidat validé.                                       |
| 4. Comparaison                  | Elle compare l'article candidat avec la sauvegarde. Si un point bloque, elle relance les étapes 3 et 4, jusqu'à 6 fois.   | Un verdict OK ou KO.                                              |
| 5. Écriture                     | Elle écrit l'article seulement si la comparaison est OK et si le contenu a changé.                                        | L'article modifié.                                                |
| 6. Suivi                        | Elle marque l'article comme modifié et « non publié ».                                                                    | Un fichier de modification et un index à jour.                    |

## Où trouver le résultat

```
rag_data/content/
├── INDEX.md                         « Article publié » repasse à Non
└── work/<slug>/
    ├── article.md                   l'article modifié
    ├── modification.json            trace de la modification
    ├── sauvegarde/article.md        l'article d'origine
    └── travail_modification/        fichiers de travail
```

## Si une étape échoue

Quand une étape signale des erreurs, Claude les corrige sans te demander ton accord, avec des scripts propres à l'article, puis relance l'étape jusqu'à ce qu'elle passe. Si la comparaison reste en échec après 6 essais, la commande s'arrête sans modifier l'article. Avec `--all`, un échec arrête seulement l'article concerné, et la commande passe au suivant.

## À savoir

- L'article d'origine est sauvegardé avant toute modification, et une sauvegarde existante n'est jamais écrasée.
- Rien n'est écrit dans l'article avant l'étape 5, et seulement si la comparaison est OK.
- Les noms imposés par une bibliothèque, ainsi que les termes `embedding`, `chunk` et `chunking`, ne sont jamais renommés ni traduits.
- Un article modifié repasse en « non publié » : il faut relancer `/publish-content` pour le republier.
- Si rien ne change dans l'article, aucun fichier n'est touché.
