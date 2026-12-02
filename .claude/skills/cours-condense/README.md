# /cours-condense

Transforme un pdf technique (souvent plusieurs dizaines de pages) en un **support de cours condensé en français**, au format PDF, avec des schémas originaux et des codes sources crées pour correspondre aux argumentaires.

***Les codes sources ont été volontairement exclus du dépot github. Si vous souhaitez les obtenir, merci de me contacter à paulromano371@gmail.com et de m'expliquer l'objectif de votre projet :-)***

## À quoi ça sert

Tu as un pdf technique, souvent en anglais. Cette commande :

- lit **tout** le pdf, sans jamais s'arrêter à certains chapitres ;
- en tire un cours en français, vivant et rédigé en vrais paragraphes (pas une suite de fiches) ;
- redessine des illustrations originales (jamais de copie des figures du pdf) ;
- crée des codes sources adaptés aux exemples ;
- livre un PDF propre, prêt à lire.

La longueur du cours n'est jamais fixée à l'avance : elle dépend uniquement de ce qui est réellement essentiel dans le pdf.

## Comment la lancer

| Commande                              | Effet                                                                                                               |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `/cours-condense <chemin_du_pdf.pdf>` | Condense ce pdf.                                                                                                    |
| `/cours-condense`                     | Affiche la liste des pdf de `corpusdedepart/` pas encore condensés, puis te demande lequel traiter (numéro ou nom). |
| `/cours-condense --all`               | Condense tous les pdf de la liste, **un par un**, puis affiche un tableau récapitulatif.                            |

Si le pdf a déjà été condensé, la commande s'arrête immédiatement sans rien écrire.

## Le déroulé, étape par étape

| Étape | Ce qui se passe                                                                                                                                  | Ce que ça produit                |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| **0** | Vérifie que le pdf n'a pas déjà été condensé.                                                                                                    | Rien (lecture seule).            |
| **1** | Découpe le pdf en pages de texte, lit chaque chapitre, puis construit le plan du cours.                                                          | `plan_cours.json`                |
| **2** | Dessine une illustration par concept clé (couleurs bleu profond et orange, titres en français).                                                  | Images PNG dans `illustrations/` |
| **3** | Rédige le cours en français, chapitre par chapitre, avec un résumé à la fin de chacun. Le code est inséré automatiquement.                       | `course.tex`, `glossaire.json`   |
| **4** | Met en forme le document LaTeX (codes, tableaux, encadrés, marges).                                                                              | `course.tex` mis en forme        |
| **5** | Corrige les accents manquants, rétablit les noms propres et outils (Azure, OpenAI, etc.) écrits à tort avec un accent, puis contrôle la qualité. | `course.tex` prêt à compiler     |
| **6** | Compile le PDF, vérifie que chaque chapitre et chaque concept du plan sont présents, puis publie le résultat.                                    | PDF final                        |

À la fin de l'étape 6, le message **COMPILATION REUSSIE !!!!** s'affiche.

## Où trouver le résultat

- **PDF livré** : `corpuscondense/<slug>.pdf`
- **Dossier de travail** : `rag_data/courscondense/<slug>/`

Le `<slug>` est le nom du pdf en minuscules, sans accents, avec des `_` à la place des espaces.

```
rag_data/courscondense/<slug>/
  extraction/        texte de chaque page du pdf
  illustrations/     schémas générés
  plan_cours.json    plan du cours
  glossaire.json     termes à traduire de façon cohérente
  course.tex         le cours en LaTeX
  scripts/           scripts propres à ce pdf
  out/               PDF compilé
```

## Si une étape échoue

La commande analyse l'erreur et la corrige elle-même, puis relance l'étape, jusqu'à ce qu'elle passe. Avant chaque correction, le fichier concerné (`plan_cours.json`, chapitres ou `course.tex`) est sauvegardé. Tu n'as rien à faire.

## À savoir

- **Accents** : tout le français produit est correctement accentué, sauf la ligature « œ », toujours écrite « oe » (noeud, coeur).
- **Un seul rédacteur** : Claude lit et rédige tout lui-même dans la session. Il ne délègue rien à un sous-agent et ne lance rien en arrière-plan.
- **Un seul Python** : les scripts utilisent uniquement `.venv-rag`, jamais le Python du système (un hook bloque l'inverse).
- **Étapes séquentielles** : jamais deux étapes en parallèle.
- **Avec `--all`** : chaque pdf est traité complètement avant de passer au suivant.
