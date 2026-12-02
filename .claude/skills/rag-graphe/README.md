# /rag-graphe

Relie les concepts d'un pdf dans un graphe de connaissances commun à tout le corpus, pour repérer les concepts partagés entre plusieurs pdf.

## À quoi ça sert

- Elle compare chaque concept extrait aux concepts déjà connus du graphe, pour savoir s'il s'agit du même concept ou d'un nouveau.
- Quand c'est évident, elle fusionne ou crée le concept toute seule. Quand c'est ambigu, elle demande l'avis de Claude.
- Elle évite de fusionner deux mots identiques qui n'ont pas le même sens dans deux pdf différents.
- Elle consolide ensuite le graphe entier, pour fusionner les doublons restants (par exemple `numpy` et `array numpy`).
- C'est la septième et dernière étape du pipeline RAG, après `/rag-concepts`.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/rag-graphe` | Affiche la liste numérotée des pdf prêts à être intégrés, puis attend ton choix (un numéro ou un nom). |
| `/rag-graphe <pdf ou document_id>` | Intègre ce pdf condensé au graphe. |
| `/rag-graphe --all` | Intègre tous les pdf de la liste, un par un, dans l'ordre, puis affiche un tableau récapitulatif avec le verdict de chacun. |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Choix du pdf | Sans argument, la commande liste les pdf dont l'extraction de concepts est terminée et qui ne sont pas encore dans le graphe. | Une liste numérotée, rien n'est modifié. |
| 1. Contrôles d'entrée | Elle vérifie que les concepts sont valides, que l'étape précédente est terminée et que Claude est disponible. | Un feu vert, ou un arrêt avec la raison. |
| 2. Résolution des concepts | Chaque concept est comparé à ceux du graphe, par lots de 10 chunks enchaînés automatiquement. Il est fusionné, créé, ou soumis à Claude s'il y a un doute. | Les concepts et leurs liens avec les chunks, ajoutés au graphe. |
| 3. Contrôles de sortie | Elle vérifie qu'il n'y a pas trop de concepts ignorés, que les comptes sont cohérents et que les liens existent. | Un verdict (ok ou bloquant). |
| 4. Consolidation | Une fois le pdf terminé, les concepts très proches de tout le graphe sont jugés par Claude, et les doublons sont fusionnés. Chaque concept prend le nom le plus fréquent du corpus. | Un graphe sans doublons. |
| 5. Résumé | Elle affiche le nombre de concepts résolus et liés. | Un court compte-rendu chiffré. |

## Où trouver le résultat

Le graphe est unique et commun à tous les pdf : chaque pdf y ajoute ses concepts sans écraser les autres.

```
rag_data/
├── db/graph/                         graphe de connaissances commun à tout le corpus
├── db/consolidation_decisions.json   mémoire des paires déjà jugées
└── work/<document_id>/
    ├── status.json                   état de l'étape et verdict
    └── graphe_progress.json          suivi de reprise
```

## Si une étape échoue

Si un contrôle d'entrée échoue, la commande s'arrête avec la raison. Si plus de 5 % des concepts sont ignorés, si les comptes sont incohérents ou s'il n'y a aucun lien, le verdict est bloquant : la commande s'arrête et ne lance pas le lot suivant. Relancer la même commande ne retente que les chunks concernés.

## À savoir

- Un concept vu seulement dans d'autres pdf n'est jamais fusionné automatiquement : Claude tranche, car le sens peut être différent.
- Un lot qui s'arrête en cours de route n'est pas une erreur : la même commande continue avec le lot suivant, et un message de retour est affiché après chaque lot.
- La consolidation se lance toute seule à la fin du pdf. Elle peut aussi se lancer seule, par exemple après avoir ajouté plusieurs pdf.
- La consolidation n'est pas suivie dans l'état de l'étape : seul son propre message de fin indique qu'elle est terminée.
- Une paire de concepts déjà jugée n'est pas rejugée, sauf si un nouveau pdf apporte un nouveau contexte.
