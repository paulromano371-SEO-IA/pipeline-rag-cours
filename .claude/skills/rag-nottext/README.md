# /rag-nottext

Décrit en français chaque image, bloc de code et formule d'un pdf déjà extrait, pour que ce contenu devienne recherchable par le reste du pipeline.

## À quoi ça sert

- Les moteurs de recherche textuels comprennent mal une formule, un bout de code ou une image : cette commande leur donne une description en langage naturel.
- Elle traite trois types d'éléments : les images, les blocs de code et les formules d'affichage (celles qui sont seules sur leur ligne).
- Chaque description est insérée juste après son élément dans le document de travail. L'élément d'origine n'est jamais modifié.
- Les images sont aussi lues par OCR (formule ou texte) et renommées avec un nom explicite.
- C'est la troisième étape du pipeline RAG, entre `/rag-extraction` et `/rag-chunking`.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/rag-nottext` | Affiche la liste numérotée des pdf prêts à être traités, puis attend ton choix (un numéro ou un nom). |
| `/rag-nottext <pdf ou document_id>` | Traite ce pdf condensé. Le `document_id` affiché par `/rag-extraction` ou le dossier de travail sont aussi acceptés. |
| `/rag-nottext --all` | Traite tous les pdf de la liste, un par un, dans l'ordre, puis affiche un tableau récapitulatif avec le verdict de chacun. |
| `--force` (en plus) | Retraite un pdf déjà terminé, en repartant de l'état d'origine. |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Choix du pdf | Sans argument, la commande liste les pdf dont l'extraction est terminée sans problème et dont cette étape n'est pas encore faite. | Une liste numérotée, rien n'est modifié. |
| 1. Bilan de départ | Elle compte les éléments à traiter (images, codes, formules), ceux déjà faits et ceux restants. | Un état des lieux affiché dans la session. |
| 2. Formules | Chaque formule d'affichage est décrite en langage naturel, par petits groupes. | Une description placée sous chaque formule. |
| 3. Blocs de code | Chaque bloc de code est décrit de la même façon. | Une description placée sous chaque bloc. |
| 4. Images | Chaque image est décrite, reconnue par OCR (formule en LaTeX ou texte détecté) puis renommée avec un nom explicite. | Une description, une transcription éventuelle, et l'image renommée. |
| 5. Traitement par lots | Si le pdf contient beaucoup d'éléments, le travail est fait par lots de 10, enchaînés automatiquement sans te demander de valider. | Un message de retour par lot avec la progression. |
| 6. Contrôles et rapport | La commande vérifie qu'aucun élément n'est en échec ou sans description, puis affiche un rapport. | Un verdict (ok ou bloquant) et un rapport chiffré. |

## Où trouver le résultat

Tout se trouve dans le dossier de travail du pdf :

```
rag_data/work/<document_id>/
├── pivot.md            document enrichi avec les descriptions
├── nottext_meta.json   détail de chaque élément traité
├── status.json         état de l'étape et verdict
└── images/             images renommées avec un nom explicite
```

## Si une étape échoue

Quand une description a un format incorrect, la commande refait automatiquement la demande (jusqu'à 3 essais au total). Si un élément échoue malgré tout, le verdict est bloquant : la commande s'arrête, te montre les échecs dans le rapport et ne propose pas de passer à `/rag-chunking`. Elle n'invente jamais de description pour combler un élément en échec.

## À savoir

- Les formules écrites à l'intérieur d'une phrase ne sont pas traitées : leur texte autour suffit déjà à les rendre recherchables.
- Si l'étape est déjà terminée pour un pdf, rien n'est refait sans `--force`.
- Avec `--force`, le document repart de son état d'origine : les descriptions ne s'empilent jamais.
- Quand une image est trop ambiguë, la description le dit explicitement au lieu d'affirmer quelque chose d'inventé.
- Un lot qui s'arrête en cours de route n'est pas une erreur : la même commande reprend là où elle s'était arrêtée.
