# /optimize-content

Améliore la lecture d'un article : chaque titre, paragraphe et section est relu comme le ferait un internaute, puis réécrit pour que les arguments s'enchaînent.

## À quoi ça sert

- Elle analyse l'article unité par unité (introduction, puis chaque section H2) et relève les problèmes d'impression humaine.
- Elle réécrit uniquement les unités qui ont des problèmes, pour que les arguments d'une section s'enchaînent.
- Elle améliore la présentation des paragraphes ciblés : gras, petits titres, listes à puces et découpages.
- Les blocs de code et les images ne sont jamais modifiés.
- Un article optimisé repasse en « non publié ».

## Comment la lancer

| Commande | Effet |
|---|---|
| `/optimize-content` | Affiche les critères de sélection, puis te demande si tu veux la liste des articles modifiés ou celle des articles non modifiés par `/modify-content`. Seuls les articles pas encore totalement optimisés sont listés, avec leur statut de publication. |
| `/optimize-content <slug ou numéro>` | Optimise cet article. Le numéro désigne un article de la liste choisie. |
| `/optimize-content --all` | Optimise tous les articles de la liste, un par un, dans l'ordre, puis affiche un tableau récapitulatif avec le verdict de chacun. |
| `--force` (en plus) | Refait une étape déjà faite (étapes 1 et 2). |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Sélection | Elle transforme le numéro en slug. | Le slug retenu. |
| 0b. Sauvegarde | Elle copie l'article avant toute modification. Une sauvegarde existante n'est jamais écrasée. | La sauvegarde de l'article. |
| 1. Analyse | Un premier passage cherche de nouveaux types de problèmes, puis chaque unité est analysée. | La liste des problèmes de chaque unité, avec une correction suggérée. |
| 2. Réécriture | Chaque unité qui a des problèmes est réécrite. Les autres sont reprises telles quelles. | Les unités réécrites. |
| 2c. Mesure | Elle compare chaque paragraphe réécrit à l'original : un paragraphe ajouté ou allongé est à rejuger. | La liste des paragraphes à rejuger. |
| 2d. Rejugement | Claude juge les paragraphes signalés, sans rien réécrire. | Les paragraphes à mettre en forme. |
| 2b. Présentation | Elle met en forme les paragraphes ciblés, et vérifie que les mots n'ont pas changé. | Les unités mises en forme. |
| 3. Assemblage | Elle assemble l'article candidat à partir des unités mises en forme. | L'article candidat. |
| 4. Écriture | Elle écrit l'article si son contenu a changé. | L'article optimisé. |
| 5. Suivi | Elle écrit le rapport d'optimisation et marque l'article « non publié ». | Un rapport avant et après, et un index à jour. |

## Où trouver le résultat

```
rag_data/content/
├── INDEX.md                          « Article publié » repasse à Non
└── work/<slug>/
    ├── article.md                    l'article optimisé
    ├── optimisation.md               problèmes relevés, texte avant et après
    ├── optimisation.json             trace de l'optimisation
    ├── sauvegarde_avant_optimisation/article.md   l'article d'origine
    └── travail_optimisation/         fichiers de travail
```

## Si une étape échoue

Les étapes qui font appel à Claude recommencent jusqu'à obtenir une réponse valide, sans limite d'essais. Si une étape s'arrête quand même, Claude corrige sans te demander ton accord, avec des scripts propres à l'article, puis relance l'étape. Un résultat manquant est aussi relancé automatiquement par l'étape suivante. Seules les erreurs d'utilisation (argument inconnu) arrêtent la commande.

## À savoir

- Aucune étape ne s'arrête pour te demander ton avis, et aucun problème relevé n'est laissé sans correction.
- Le texte ne cite jamais un pdf ni un ouvrage, et ne mentionne jamais une modification.
- Les termes conservés (anglicismes et acronymes du domaine IA) restent tels quels.
- Un exemple qui ne vient pas du corpus est présenté comme fictif ou illustratif, jamais comme un fait.
- Un article déjà optimisé n'apparaît plus dans la liste, mais reste optimisable en donnant son slug : l'optimisation précédente est alors remise à zéro.
