# /rag-concepts

Repère les concepts importants dans chaque chunk d'un pdf, pour préparer la construction du graphe de connaissances.

## À quoi ça sert

- Elle lit chaque chunk (hors bruit) et en extrait 3 à 8 concepts significatifs.
- Pour chaque concept, elle note son nom, sa forme canonique, son type et une définition courte de 5 à 12 mots.
- La définition dit ce que le mot désigne dans ce passage : elle évite de confondre deux mots identiques qui n'ont pas le même sens (par exemple `lambda`, fonction Python ou paramètre de régularisation).
- Un chunk dont l'extraction échoue est ignoré et noté, sans bloquer les autres.
- C'est la sixième étape du pipeline RAG, après `/rag-index` et avant `/rag-graphe`.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/rag-concepts` | Affiche la liste numérotée des pdf prêts à être traités, puis attend ton choix (un numéro ou un nom). |
| `/rag-concepts <pdf ou document_id>` | Traite ce pdf condensé. Le `document_id` ou le dossier de travail sont aussi acceptés. |
| `/rag-concepts --all` | Traite tous les pdf de la liste, un par un, dans l'ordre, puis affiche un tableau récapitulatif avec le verdict de chacun. |
| `--force` (en plus) | Retraite même si l'étape est déjà terminée. |
| `--reset` (en plus) | Supprime les concepts déjà extraits et repart de zéro. |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Choix du pdf | Sans argument, la commande liste les pdf dont l'indexation est terminée et dont l'extraction de concepts n'est pas encore faite. | Une liste numérotée, rien n'est modifié. |
| 1. Contrôles d'entrée | Elle vérifie que les chunks sont valides, que le découpage est terminé et que Claude est disponible. | Un feu vert, ou un arrêt avec la raison. |
| 2. Extraction par lots | Chaque chunk est envoyé à Claude, par lots de 10 enchaînés automatiquement, sans te demander de valider. | Les concepts de chaque chunk, enregistrés au fur et à mesure. |
| 3. Contrôles de sortie | Elle vérifie qu'il n'y a pas trop de chunks sans concepts et signale les concepts sans définition. | Un verdict (ok ou bloquant) et d'éventuels avertissements. |
| 4. Résumé | Elle affiche le nombre total de concepts extraits et le nombre de chunks ignorés. | Un court compte-rendu chiffré. |

## Où trouver le résultat

Tout se trouve dans le dossier de travail du pdf :

```
rag_data/work/<document_id>/
├── concepts.json   les concepts extraits, chunk par chunk
└── status.json     état de l'étape et verdict
```

## Si une étape échoue

Si un contrôle d'entrée échoue, la commande s'arrête avec la raison. Si plus de 5 % des chunks n'ont aucun concept, ou si aucun concept n'est extrait, le verdict est bloquant : la commande s'arrête et ne passe pas à `/rag-graphe`. Relancer la même commande retente les chunks en échec.

## À savoir

- Le travail est enregistré après chaque chunk : une interruption ne fait perdre au plus qu'un chunk, et la relance reprend où elle s'était arrêtée.
- Un lot qui s'arrête en cours de route n'est pas une erreur : la même commande continue avec le lot suivant.
- Un message de retour est affiché après chaque lot.
- Si plus de 10 % des concepts n'ont pas de définition, un avertissement est affiché : le plus simple est de relancer avec `--reset`.
- Chaque chunk demande un appel à Claude : plus le pdf est gros, plus l'étape est longue.
