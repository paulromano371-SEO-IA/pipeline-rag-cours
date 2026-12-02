# /rag-chunking

Découpe le document de travail d'un pdf en petits morceaux (appelés chunks), prêts à être indexés pour la recherche.

## À quoi ça sert

- Elle découpe le texte du pdf en morceaux d'environ 400 tokens, avec un recouvrement d'un bloc entre deux morceaux voisins.
- Elle ne coupe jamais un bloc de code, une image ou une formule : ils restent entiers.
- Elle associe chaque bloc de code, image ou formule à sa description : la description sert à la recherche, le contenu d'origine sert à la citation.
- Elle exclut les sections sans vrai contenu (table des matières, index, bibliographie, annexes, glossaire, etc.).
- C'est la quatrième étape du pipeline RAG, après `/rag-nottext` et avant `/rag-index`. Aucun appel à Claude n'est fait.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/rag-chunking` | Affiche la liste numérotée des pdf prêts à être découpés, puis attend ton choix (un numéro ou un nom). |
| `/rag-chunking <pdf ou document_id>` | Découpe ce pdf condensé. Le `document_id` ou le dossier de travail sont aussi acceptés. |
| `/rag-chunking --all` | Découpe tous les pdf de la liste, un par un, dans l'ordre, puis affiche un tableau récapitulatif avec le verdict de chacun. |
| `--force` (en plus) | Refait le découpage même s'il est déjà terminé. |
| `--target-tokens N` | Change la taille cible des morceaux (400 par défaut). |
| `--overlap-blocks N` | Change le recouvrement entre morceaux (1 bloc par défaut). |
| `--keep-structural` | Conserve les sections structurelles au lieu de les exclure. |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Choix du pdf | Sans argument, la commande liste les pdf dont l'étape précédente est terminée et dont le découpage n'est pas encore fait. | Une liste numérotée, rien n'est modifié. |
| 1. Contrôles d'entrée | Elle vérifie que les étapes précédentes sont terminées sans problème et qu'aucun code, image ou formule n'est sans description. | Un feu vert, ou un arrêt avec la raison. |
| 2. Retrait des sections structurelles | Les sections comme la table des matières ou la bibliographie sont retirées avant le découpage. | La liste des sections exclues, affichée dans la session. |
| 3. Découpage | Le texte est découpé en morceaux d'environ 400 tokens, sur des frontières de phrase pour la prose. | Les chunks, avec leur fil d'ariane de titres. |
| 4. Contrôles de sortie | Elle vérifie que le fichier est valide, qu'aucun bloc de code n'est coupé et qu'aucune section exclue ne s'est glissée dans un chunk. | Un verdict (ok ou bloquant). |
| 5. Résumé | Elle affiche le nombre de chunks, la taille moyenne, le nombre de chunks avec du code et la part de chunks sans titre. | Un court compte-rendu chiffré. |

## Où trouver le résultat

Tout se trouve dans le dossier de travail du pdf :

```
rag_data/work/<document_id>/
├── chunks.json   les chunks produits
├── status.json   état de l'étape et verdict
└── pivot.md      document de travail, jamais modifié par cette étape
```

## Si une étape échoue

Si un contrôle d'entrée échoue, la commande s'arrête avec la raison. Si un contrôle de sortie est bloquant, l'étape est marquée en échec : la commande s'arrête et ne propose pas de passer à `/rag-index`.

## À savoir

- Un bloc de code, une image ou une formule plus grand que la taille cible reste entier dans son propre chunk, même s'il dépasse la cible.
- Les sections structurelles exclues ne sont ni indexées ni utilisées dans la suite du pipeline, mais restent présentes dans le document de travail.
- Si la plupart des chunks n'ont pas de fil d'ariane, c'est seulement signalé : la recherche fonctionne, avec un peu moins de contexte.
- Si le découpage est déjà terminé, rien n'est refait sans `--force`.
