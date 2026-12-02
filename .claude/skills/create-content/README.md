# /create-content

Rédige un article web pédagogique à partir d'une expression ou d'une question, en s'appuyant uniquement sur le contenu des pdf déjà intégrés au RAG.

## À quoi ça sert

- Elle transforme la connaissance du corpus en un seul article agréable à lire, avec un plan propre à ce que le lecteur cherche vraiment.
- Tous les faits viennent du corpus : textes, formules, images et code. Rien n'est comblé avec des connaissances générales.
- Elle tient compte des articles déjà écrits pour ne rien redire, et note les liens à poser plus tard dans le plan.
- Elle produit l'article au format Markdown avec ses informations SEO, ses images et une image de couverture.
- Elle termine par un rapport : intention retenue, voisins, couverture, lacunes du corpus et verdict.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/create-content <expression>` | Rédige l'article correspondant à l'expression ou à la question. |
| `/create-content` | Affiche deux listes numérotées de questions recommandées (« Opportunité » puis « Très probable »), puis te demande le numéro à traiter. |
| `/create-content --serie A,B` | Traite, une par une, les questions de la liste numérotée de A à B inclus. À utiliser seulement après l'affichage des listes dans la même conversation. |
| `/create-content --liste <fichier.txt>` | Traite, une par une, les expressions d'un fichier du dossier `expressions/` (une expression par ligne). |
| `--force` (en plus) | Refait une étape déjà terminée. |

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Cadrage | Elle définit l'intention du lecteur, sa question, la promesse de l'article et ce qui est hors sujet. | La section « Cadrage » du plan. |
| 1. Facettes | Elle déduit de l'intention les angles que l'article doit couvrir. | La section « Facettes » du plan. |
| 2a. Voisins | Elle repère les articles existants proches du sujet et les lit en entier. | La section « Voisins » du plan. |
| 2b. Croisement | Elle regarde, pour chaque facette, si un voisin la couvre déjà et décide quoi faire. | Les colonnes « Voisin » et « Décision » des facettes. |
| 2c. Collecte | Elle rassemble dans le corpus les passages, formules, images et codes utiles, et vérifie les lacunes. | Le dossier de matière première de l'article. |
| 3. Plan | Elle lit tout le dossier et arrête le plan : une ligne par titre H2, avec ses sources prévues. | La section « Plan » du plan. |
| 4. Rédaction | Elle écrit l'article à partir du plan et du dossier. | L'article avec son frontmatter SEO. |
| 5. Sommaire et vérification | Elle génère le sommaire, vérifie l'article, et le fait corriger si besoin, jusqu'à 10 tours. | Un article conforme, ou un échec. |
| 6. Couverture | Elle crée l'image de couverture, sans appel à Claude. | Une image de 1200 sur 630. |
| 7. Index | Elle ajoute la ligne de l'article dans l'index des contenus. | L'index à jour, article marqué « non publié ». |
| 8. Totaux de tokens | Elle additionne les tokens consommés, après le rapport final. | Un tableau de totaux. |

## Où trouver le résultat

```
rag_data/content/
├── INDEX.md                      une ligne par contenu
└── work/<slug>/
    ├── article.md                l'article
    ├── plan.md                   cadrage, facettes, voisins et plan
    ├── dossier.md                matière première tirée du corpus
    ├── images/                   images de l'article
    ├── <slug>.png                image de couverture
    └── totaltoken.jsonl          total des tokens de l'article
```

## Si une étape échoue

Une étape en échec arrête la commande : l'étape suivante n'est pas lancée. Claude peut alors corriger sans te demander ton accord, en créant des scripts propres à l'article dans son dossier de travail, puis relancer l'étape. Si le corpus ne contient rien sur le sujet, la commande s'arrête et le dit franchement : aucun article n'est écrit de mémoire. Avec `--serie` ou `--liste`, un échec arrête toute la série, et les articles déjà terminés restent en place.

## À savoir

- Les étapes déjà faites sont sautées à la relance : une commande interrompue reprend où elle s'était arrêtée.
- Les articles existants ne sont jamais modifiés, et rien n'est supprimé.
- L'article ne mentionne jamais les pdf sources, ni les autres articles du site : les liens sont notés dans le plan et posés à la publication.
- Les blocs de code ne sont jamais réécrits, et chaque formule est expliquée en français clair.
- Le rapport final distingue ce qui est « absent du corpus » (vérifié) de ce qui est simplement « non remonté par les requêtes ».
- L'étape suivante est `/publish-content <slug>`.
