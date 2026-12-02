# /rag-extraction

Transforme un pdf de cours condensé en un fichier texte structuré (« pivot »), prêt pour les étapes suivantes du pipeline RAG.

## À quoi ça sert

- Lire un pdf de cours condensé et en extraire le texte, les titres, les blocs de code et les images.
- Réparer les défauts du texte extrait (par exemple les ligatures abîmées).
- Comparer le résultat avec la source du cours condensé pour vérifier que rien n'a été déformé.
- Corriger automatiquement les problèmes détectés.
- Produire un verdict clair : l'extraction est exploitable ou non.

## Comment la lancer

| Commande | Effet |
| --- | --- |
| `/rag-extraction` | Affiche la liste des pdf à extraire et attend ton choix (un numéro ou un nom). |
| `/rag-extraction <chemin_du_pdf_condensé>` | Traite ce pdf. |
| `/rag-extraction --all` | Traite tous les pdf de la liste, un par un, puis affiche un tableau récapitulatif avec le verdict de chacun. |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
| --- | --- | --- |
| 1 – Extraction | Le pdf est lu et converti en texte structuré. Les ligatures abîmées sont réparées. | Le fichier `pivot.md`, les images et les informations sur le document. |
| 2 – Vérification | Le pivot est comparé à la source du cours condensé. Les titres bloquants sont corrigés d'après cette source. | Un rapport de vérification. Une copie de l'ancien pivot est gardée si des titres ont été corrigés. |
| 3 – Verdict | Le résultat final est évalué et un rapport est affiché. | Le fichier de statut. Le message « EXTRACTION REUSSIE !!!! » si tout est bon. |

## Où trouver le résultat

Tout est dans le dossier de travail `rag_data/work/<document_id>/` :

```
rag_data/work/<document_id>/
├── pivot.md                  le texte structuré (titres, code, texte, images)
├── images/                   les images et les formules
├── meta.json                 l'identité du document
├── status.json              le verdict de l'extraction
└── pivot.avant_correction.md copie de l'ancien pivot, si des titres ont été corrigés
```

## Si une étape échoue

La correction est automatique. Claude sauvegarde le pivot, corrige uniquement les défauts signalés (au besoin avec des scripts faits sur mesure pour ce pdf), puis relance l'étape. Il continue jusqu'à ce que l'étape passe, sans te demander ton accord.

## À savoir

- Rien n'est jamais supprimé dans `rag_data/`.
- Si l'étape 2 signale un pivot extrait avec une ancienne version, l'étape 1 est relancée avec `--force`.
- Si une correction demande de modifier un outil commun de la commande, Claude vérifie d'abord qu'aucun cours déjà traité n'est affecté. À la moindre régression, il s'arrête et te demande la permission.
- Une fois l'extraction réussie, tu peux lancer `/rag-nottext`.
