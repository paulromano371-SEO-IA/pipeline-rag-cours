# /maillage

Propose, pour chaque article publié, les liens internes possibles vers les autres articles, sous forme d'un rapport.

## À quoi ça sert

- Elle repère dans le texte d'un article les expressions qui peuvent servir de liens (les ancres) vers d'autres articles.
- Elle ne propose un lien que si la page cible traite vraiment le sujet de l'ancre en profondeur, avec un passage de la cible cité comme preuve.
- Elle vise la précision : zéro lien est une réponse normale, et il n'y a jamais plus d'un lien par page cible.
- Elle écrit un rapport par article, sans modifier aucun article ni WordPress : elle lit seulement les adresses publiques des articles.
- Appliquer les liens sur WordPress relève ensuite de `/publish-maillage`.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/maillage` | Affiche l'état des lieux, puis la liste numérotée des articles publiés sans rapport de maillage, et te demande lequel traiter. |
| `/maillage <slug ou numéro>` | Traite cet article. Le numéro désigne le dossier dans l'ordre alphabétique de `rag_data/content/work/`. |
| `/maillage --all` | Traite tous les articles publiés sans rapport, un par un. Chaque rapport est affiché avant de passer au suivant. |

Si tous les articles publiés ont déjà un rapport, la commande l'indique et s'arrête.

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| Début. État des lieux | Elle lit ce qui est déjà fait (index, graphe, paires, rapports) et ce qui reste à faire. Rien n'est modifié. | Deux retours : « déjà fait » et « reste à faire ». |
| 0. Liste | Elle liste les articles publiés qui n'ont pas encore de rapport. | Une liste numérotée. |
| 1. Index et graphe | Pour chaque article, elle découpe le texte, l'indexe et en extrait les concepts, puis construit un graphe de concepts propre aux articles. Elle ne refait que ce qui a changé. | Une base de recherche et un graphe des articles. |
| 2. Paires | Pour chaque article source, elle classe les articles cibles qui traitent en profondeur des concepts que la source mentionne. Un concept cité une seule fois ne crée aucune paire. | Les paires source et cibles. |
| 3. Liens | Pour chaque paire, Claude lit la source et la cible en entier et propose au plus 2 ancres avec une preuve. Un second appel indépendant vérifie que l'ancre nomme bien le sujet de la cible. | Le rapport de l'article. |

## Où trouver le résultat

```
rag_data/maillage/
├── INDEX.md                    une ligne par article
├── pairs/                      paires de chaque source
├── db/                         bases propres au maillage
└── work/<slug>/
    ├── <slug>.md               rapport lisible : liens proposés
    ├── <slug>.json             les mêmes liens, exploitables
    ├── usage.jsonl             journal des appels à Claude
    └── totaltoken.jsonl        total des tokens de l'article
```

Le rapport donne pour chaque lien l'ancre, la cible, la preuve, la section et la phrase de contexte, puis les cibles lues sans lien.

## Si une étape échoue

Quand une étape échoue ou signale un point bloquant, Claude le corrige sans te demander ton accord, puis relance l'étape jusqu'à ce qu'elle passe. S'il faut modifier un script de la commande, il en fait d'abord une sauvegarde et vérifie qu'il n'y a aucune régression. En cas de régression, il s'arrête et te demande la permission. Un travail partiel (temps écoulé) n'est pas une erreur : la même commande reprend là où elle s'était arrêtée.

## À savoir

- Aucun lien n'est jamais proposé dans un titre ni dans le sommaire. Les autres zones, comme « À retenir » ou la FAQ, sont du texte comme un autre.
- Au plus 2 liens par paragraphe, jamais deux fois la même ancre, jamais deux liens vers la même page.
- Les sorties de chaque étape sont recopiées dans la session, et chaque rapport est affiché dès qu'il est prêt.
- Si WordPress est injoignable, aucune adresse d'article ne peut être récupérée et la commande s'arrête.
- Les dossiers `db/` et `work/` ne doivent jamais être supprimés à la main.
