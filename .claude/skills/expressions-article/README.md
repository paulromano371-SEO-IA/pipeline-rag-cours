# /expressions-article

Repère, dans un article déjà écrit, les expressions techniques qui méritent leur propre article, et propose les commandes `/create-content` à lancer.

## À quoi ça sert

- Elle lit un article et repère les méthodes, outils, concepts, métriques et acronymes qu'il cite.
- Pour chacun, elle décide s'il mérite un nouvel article, s'il a déjà le sien, s'il n'est cité qu'en passant ou si son sens reste ambigu.
- Elle s'appuie sur le graphe de connaissances et sur les articles déjà publiés, mais c'est Claude qui tranche.
- Elle te donne les commandes `/create-content` prêtes à lancer, sans en lancer aucune.
- Elle ne modifie jamais un article, ni le graphe, ni WordPress.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/expressions-article` | Affiche la liste numérotée des articles publiés qui n'ont pas encore de rapport, puis attend ton choix. |
| `/expressions-article <slug ou numéro>` | Analyse cet article. |
| `/expressions-article --all` | Analyse tous les articles de la liste, un par un, dans l'ordre. Le nombre d'articles et le coût sont annoncés, puis la commande attend ton feu vert. |
| `--refaire` (en plus) | Réanalyse aussi les articles qui ont déjà un rapport, par exemple après l'ajout d'un pdf au RAG. |

Si tous les articles publiés ont déjà un rapport, la commande l'indique et propose `/expressions-article --refaire`.

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Sélection | La commande liste les articles publiés sans rapport et transforme ton numéro en slug. Aucun appel à Claude. | La liste numérotée, ou le slug retenu. |
| 1. Extraction | Claude relève les expressions techniques du texte. Chaque expression et chaque passage cité sont vérifiés mot pour mot dans l'article, et ce qui n'y figure pas est écarté. | La liste des expressions, avec leur phrase source. |
| 2. Vérifications | La commande consulte le graphe (type, sens, nombre de pdf) et cherche si un article du même sujet existe déjà. Ce ne sont que des indications. | Des signalements pour aider à juger. |
| 3. Jugement | Claude classe chaque expression : nouveau sujet, déjà traitée, secondaire ou ambiguë. | Une décision justifiée par une phrase et un passage. |
| 4. Rapport | Le rapport est écrit, puis les fichiers de suivi sont mis à jour. | Le rapport de l'article, avec les commandes `/create-content` à lancer. |

Chaque article demande au plus deux appels à Claude, soit environ 30 à 60 secondes.

## Où trouver le résultat

```
rag_data/expressions/
├── INDEX.md                  une ligne par article analysé
├── EXPRESSIONS.md            tous les nouveaux sujets à rédiger
└── work/<slug>/
    ├── expressions.md        rapport lisible de l'article
    ├── expressions.json      toutes les expressions et leur catégorie
    ├── usage.jsonl           détail des appels à Claude
    └── totaltoken.jsonl      total des tokens de l'article
```

## Si une étape échoue

Si l'analyse prend trop de temps, elle s'arrête proprement en gardant sa progression : la même commande, relancée à l'identique, reprend sans refaire les appels déjà faits. Si un article échoue pour une autre raison, l'erreur est signalée, et avec `--all` les articles suivants sont tout de même traités.

## À savoir

- Le rapport ne montre pas les expressions secondaires (citées en passant) : seuls les nouveaux sujets, les sujets déjà traités, les points à vérifier et les ambiguïtés y figurent.
- Une expression est marquée « à vérifier » quand un article proche existe déjà, ou quand aucun passage du corpus ne la nomme.
- La question proposée pour `/create-content` est écrite par Claude : relis-la avant de la lancer.
- Une expression absente du graphe n'est pas écartée pour autant.
- Avec `--all`, chaque rapport est affiché dès que l'article est terminé.
