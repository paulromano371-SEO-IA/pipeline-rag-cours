# /ragpipeline

Enchaîne toutes les étapes du pipeline RAG sur un pdf, de bout en bout, pour l'intégrer à la base de connaissances.

## À quoi ça sert

- Elle lance les 7 étapes du pipeline les unes après les autres, sans te demander de valider entre deux étapes.
- Chaque étape est une commande à part entière : `/cours-condense`, `/rag-extraction`, `/rag-nottext`, `/rag-chunking`, `/rag-index`, `/rag-concepts` puis `/rag-graphe`.
- Elle saute automatiquement les étapes déjà terminées : relancer la commande sur le même pdf reprend où elle s'était arrêtée.
- Elle s'arrête dès qu'une étape signale une anomalie et t'explique la cause.
- Elle peut aussi refaire un pdf déjà traité, à partir de l'étape de ton choix.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/ragpipeline` | Affiche la liste numérotée des pdf de départ pas encore traités de bout en bout, sans rien lancer. |
| `/ragpipeline <pdf>` | Lance toutes les étapes sur ce pdf. |
| `/ragpipeline <pdf> --from <étape>` | Refait le pipeline à partir de l'étape indiquée : `courscondense`, `extraction`, `nottext`, `chunking`, `index`, `concepts` ou `graphe`. |
| `/ragpipeline <pdf> --force` | Refait chaque étape à partir de l'extraction, même si elle est déjà terminée. |
| `/ragpipeline <pdf> --reset` | Reconstruit uniquement les concepts et le graphe. |
| `/ragpipeline <pdf> --clear-graph` | Vide tout le graphe commun, puis reconstruit ce pdf. Les autres pdf devront être relancés ensuite. |

Ces options n'ont d'effet que si tu les écris dans ta commande. Elles écrasent des données de ce pdf.

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Vérification | Elle regarde si le pdf a déjà été condensé. Si oui, l'étape 1 est sautée. | Une ligne qui indique si l'étape 1 est faite ou sautée. |
| 1. `/cours-condense` | Elle condense le pdf en un cours en français. C'est l'étape la plus longue. | Le pdf condensé, publié dans `corpuscondense/`. |
| 2. `/rag-extraction` | Elle extrait le texte et les images du pdf condensé. | Le document de travail et ses images. |
| 3. `/rag-nottext` | Elle décrit en français les images, les blocs de code et les formules. | Le document de travail enrichi de descriptions. |
| 4. `/rag-chunking` | Elle découpe le document en morceaux prêts à être indexés. | Les chunks. |
| 5. `/rag-index` | Elle range les chunks dans la base de recherche commune. | Les chunks dans la base vectorielle. |
| 6. `/rag-concepts` | Elle repère les concepts importants dans chaque chunk. | La liste des concepts par chunk. |
| 7. `/rag-graphe` | Elle relie les concepts dans le graphe commun, puis fusionne les doublons. | Le graphe de connaissances à jour. |

## Où trouver le résultat

Tout est centralisé dans le dossier `rag_data/` :

```
corpusdedepart/              pdf sources
corpuscondense/              pdf condensés en français
rag_data/
├── courscondense/<slug>/    dossier de travail de la condensation
├── work/<document_id>/      fichiers intermédiaires du pdf
├── db/vector/               base de recherche commune
└── db/graph/                graphe de connaissances commun
```

## Si une étape échoue

Le pipeline s'arrête et te rapporte la cause, sans enchaîner sur l'étape suivante. Il ne corrige rien en silence et n'invente rien pour passer outre : c'est toi qui décides de relancer. Pour `/cours-condense`, une erreur d'exécution suit d'abord sa propre procédure de correction automatique.

## À savoir

- Les étapes 3, 6 et 7 sont faites par lots de 10, enchaînés automatiquement. Un message de retour est affiché après chaque lot.
- Si le pdf est déjà condensé, l'étape 1 est sautée. Une recondensation n'est jamais lancée par ce pipeline.
- Les étapes 2, 4 et 5 ne font aucun appel à Claude.
- Le dossier `rag_data/` n'est jamais supprimé.
- À la fin, un résumé indique le nombre de chunks, de concepts et de mentions liées, ainsi que les problèmes rencontrés.
