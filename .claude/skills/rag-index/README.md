# /rag-index

Transforme les chunks d'un pdf en vecteurs et les range dans la base de recherche commune à tout le corpus.

## À quoi ça sert

- Elle convertit chaque chunk en un vecteur numérique (un « embedding ») avec un modèle local, sans clé API.
- Elle range ces vecteurs dans une base de recherche unique, partagée par tous les pdf du corpus.
- Elle écarte les chunks de bruit, par exemple des motifs de hachures mal extraits d'un diagramme.
- Elle vérifie à la fin que la base contient bien ce qu'elle devait contenir.
- C'est la cinquième étape du pipeline RAG, après `/rag-chunking`. Aucun appel à Claude n'est fait.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/rag-index` | Affiche la liste numérotée des pdf prêts à être indexés, puis attend ton choix (un numéro ou un nom). |
| `/rag-index <pdf ou document_id>` | Indexe ce pdf condensé. Le `document_id` ou le dossier de travail sont aussi acceptés. |
| `/rag-index --all` | Indexe tous les pdf de la liste, un par un, dans l'ordre, puis affiche un tableau récapitulatif avec le verdict de chacun. |
| `--force` (en plus) | Réindexe même si l'étape est déjà terminée. |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Choix du pdf | Sans argument, la commande liste les pdf dont le découpage est terminé et dont l'indexation n'est pas encore faite. | Une liste numérotée, rien n'est modifié. |
| 1. Contrôles d'entrée | Elle vérifie que les chunks sont valides, que le découpage est terminé et qu'au moins un chunk peut être indexé. | Un feu vert, ou un arrêt avec la raison. |
| 2. Tri du bruit | Les chunks qui sont presque sans lettres sont écartés. | Le nombre de chunks ignorés. |
| 3. Indexation | Chaque chunk retenu est converti en vecteur puis ajouté à la base commune. Si le pdf était déjà indexé, ses anciens chunks sont d'abord supprimés. | Les chunks du pdf dans la base. |
| 4. Contrôles de sortie | Elle compte les chunks présents dans la base et fait une recherche de test qui doit retrouver le premier chunk. | Un verdict (ok ou bloquant). |
| 5. Résumé | Elle affiche le nombre de chunks indexés, le nombre de chunks ignorés et le modèle utilisé. | Un court compte-rendu chiffré. |

## Où trouver le résultat

La base est unique et commune à tous les pdf : chaque pdf y ajoute ses chunks sans écraser les autres.

```
rag_data/
├── db/vector/                  base de recherche commune à tout le corpus
└── work/<document_id>/
    └── status.json             état de l'étape et verdict
```

## Si une étape échoue

Si un contrôle d'entrée échoue, la commande s'arrête avec la raison. Si un contrôle de sortie échoue, par exemple un nombre de chunks différent de celui attendu, l'étape est marquée en échec et la commande s'arrête.

## À savoir

- Les chunks ignorés comme bruit sont un filtrage voulu, pas un défaut.
- Réindexer un pdf remplace entièrement ses anciens chunks : il ne reste jamais d'entrées périmées.
- Si l'étape est notée comme terminée mais que la base ne contient plus le pdf, la commande le détecte et réindexe.
- L'indexation n'est pas nécessaire pour enchaîner sur `/rag-concepts` : elle sert à la recherche dans le RAG.
