# ![](/images/logo.png)

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-Apache%202.0-blue.svg" alt="licence"></a>
  <a href="https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/wiki"><img src="https://img.shields.io/badge/📖%20documentation-wiki-1f6feb" alt="wiki"></a>
</p>

                 Rag4Wordpress est né de l'idée de rendre accessible l'apprentissage de l'IA.

![](/images/1ereimage.png)

Cette solution transforme des pdfs techniques complexes en **supports de cours condensé pédagogiques de grande qualité et en français**, puis ingère ces supports dans une base de connaissance interrogeable : recherche vectorielle (RAG classique)  et graphe de concepts (GraphRAG), le tout via une série de [skills Claude Code](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills) enchaînés.

**Objectif** : vulgariser des pdfs techniques complexes pour en tirer des contenus web très pédagogiques et uniques. Le corpus condensé et ingéré est la seule source de faits : chaque article est rédigé à partir de ce que contiennent réellement les supports condensés, puis envoyé sur un site WordPress.

> 📖 Une documentation détaillée, commande par commande, est disponible dans le [wiki du projet](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/wiki).

## 🎬 Démo

https://github.com/user-attachments/assets/a3aa5ace-ee9b-4e75-a6d0-2f9c8ba0b6e1

## 💰 Tout le pipeline tourne sur un abonnement Claude Pro, sans API

Rag4Wordpress n'utilise jamais l'API payante d'Anthropic. Chaque agent appelle Claude Code en mode `claude -p` (sans interface), ce qui consomme l'abonnement **Claude Pro** au lieu d'une facture au token.

![Tableau de bord des coûts](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/wiki/images/tableau-de-bord-couts.png)

### Les chiffres réels du projet (13/10/2026 → 03/12/2026)

|                                                     |                                       |
| --------------------------------------------------- | -------------------------------------:|
| Appels à Claude                                     | **497 547** en 52 jours               |
| Coût si tout était passé par l'API (Haiku 5.5, TTC) | **1 166,74 €**                        |
| Abonnement Claude Pro                               | 21,60 € / mois                        |
| Coût réel de l'abonnement sur 52 jours (prorata)    | **36,90 €**                           |
| **Économie sur la période**                         | **1 129,84 €**, soit environ **97 %** |

> Prorata : 21,60 € ÷ 30,44 jours (mois moyen) × 52 jours = 36,90 €

### Pourquoi ça coûte si peu

- **Un forfait au lieu d'un compteur** : l'abonnement est fixe, quel que soit le nombre d'appels.
- **Le cache est utilisé au maximum** : 4,2 milliards de tokens ont été relus depuis le cache soit environ 2/3 des tokens totaux. Chaque appel commence par la même partie fixe, que Claude n'a pas besoin de retraiter.
- **Des appels courts et ciblés** : il n'y a que 1 million de tokens d'entrée non mis en cache, pour près d'un demi-million d'appels.
- Une **ingénierie avancée** des taches déterministes jamais soumises à Claude.
- Un **Harnais sur mesure** inclus dans le projet qui évite toute dérive de jugement de Claude.
- **Utilisation du modèle Haiku 5.5** le moins cher de Claude qui est très efficace lorsque les agents sont rigoureusement développés.

### Ce que coûterait chaque agent avec l'API

| Agent                  | Coût équivalent API | Appels  |
| ---------------------- | -------------------:| -------:|
| `/cours-condense`      | 446,86 €            | 1 055   |
| `/rag-graphe`          | 363,82 €            | 452 051 |
| `/optimize-content`    | 151,97 €            | 16 999  |
| `/maillage`            | 75,33 €             | 16 361  |
| `/create-content`      | 39,71 €             | 1 393   |
| `/rag-concepts`        | 30,58 €             | 4 099   |
| `/expressions-article` | 27,78 €             | 2 289   |
| `/modify-content`      | 16,63 €             | 1 441   |
| `/rag-nottext`         | 14,06 €             | 1 859   |

> 💡 **À retenir** : sur une API facturée au token, le même travail aurait coûté **1 166,74 €** en 52 jours. Avec un abonnement Claude Pro, il a coûté **36,90 €**.

## Sommaire

- [Vue d'ensemble du pipeline](#vue-ensemble)
- [Les 15 étapes](#etapes)
  - [1. `/cours-condense`](#etape-1)
  - [2. `/rag-extraction`](#etape-2)
  - [3. `/rag-nottext`](#etape-3)
  - [4. `/rag-chunking`](#etape-4)
  - [5. `/rag-index`](#etape-5)
  - [6. `/rag-concepts`](#etape-6)
  - [7. `/rag-graphe`](#etape-7)
  - [8. `/rag-integrity`](#etape-8)
  - [9. `/expressions-article`](#etape-9)
  - [10. `/create-content`](#etape-10)
  - [11. `/modify-content`](#etape-11)
  - [12. `/optimize-content`](#etape-12)
  - [13. `/publish-content`](#etape-13)
  - [14. `/maillage`](#etape-14)
  - [15. `/publish-maillage`](#etape-15)
- [Orchestrateur `/ragpipeline`](#orchestrateur)
- [Outils d'analyse et d'exploration](#outils)
- [Organisation des données](#organisation-des-donnees)
- [Installation](#installation)
- [Exploitation dans Claude Desktop](#exploitation)

<a id="vue-ensemble"></a>

## Vue d'ensemble du pipeline

```
pdf (corpusdedepart/)
      │
      ▼
1. /cours-condense   →  cours condensé en français, PDF (corpuscondense/)
      │
      ▼
2. /rag-extraction   →  markdown pivot structuré + images extraites du cours condensé
      │
      ▼
3. /rag-nottext       →  description en langage naturel des images, du code et des formules
      │
      ▼
4. /rag-chunking     →  découpage en chunks embeddables
      │
      ▼
5. /rag-index        →  indexation vectorielle (base Chroma)
      │
      ▼
6. /rag-concepts     →  extraction des concepts de chaque chunk
      │
      ▼
7. /rag-graphe       →  résolution des concepts en entités, graphe de connaissances (Kuzu)
      │
      ▼
8. /rag-integrity    →  audit de qualité du graphe (à la demande, transversal au corpus)
      │
      ▼
9. /expressions-article  →  détection des expressions méritant un article dédié, vérifiées dans le graphe
      │
      ▼
10. /create-content  →  création d'un article web pédagogique (Markdown, frontmatter SEO, images)
      │
      ▼
11. /modify-content  →  modification des blocs de code d'un article (commentaires et noms en français, langage indiqué)
      │
      ▼
12. /optimize-content →  optimisation de la lecture d'un article (titres, paragraphes, enchaînement des sections)
      │
      ▼
13. /publish-content →  publication d'un article en brouillon WordPress (images, texte alternatif, légendes)
      │
      ▼
14. /maillage        →  propositions de liens internes entre articles
      │
      ▼
15. /publish-maillage →  publication des liens internes dans les articles déjà en ligne
```

Les étapes 1 à 7 forment l'**ingestion** d'un pdf dans la base RAG. Les étapes 8 à 15 exploitent ensuite ce corpus : audit, rédaction d'articles, modification du code, optimisation de la lecture, publication et maillage.

Chaque étape est une commande indépendante (un skill Claude Code), invocable seule. Les étapes 1 à 7 peuvent être enchaînées automatiquement par l'orchestrateur `/ragpipeline`.

<a id="etapes"></a>

## Les étapes en détail

<a id="etape-1"></a>

### 1. `/cours-condense` - Génération du cours condensé · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/cours-condense "Lien vers la commande cours-condense")

`/cours-condense <chemin_vers_livre.pdf>`

Lit le pdf source **intégralement** (jamais un extrait) et produit un support de cours condensé en français, compilé en PDF via LaTeX. Le texte est réécrit dans un ton pédagogique, les codes sources et les illustrations sont créées pour appuyer les explications. Aucune longueur cible n'est fixée à l'avance : le plan et la compression découlent uniquement du contenu réellement essentiel du pdf.

**Exemple de support condensé** : 

![](/images/exemple_titre_support_condensé.png)

![](/images/exemple_sommaire_support_condensé.png)

<a id="etape-2"></a>

### 2. `/rag-extraction` - Conversion en markdown pivot · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/rag-extraction "Lien vers la commande rag-extraction")

`/rag-extraction <chemin_vers_pdf_condense>`

Convertit le PDF condensé (sortie de l'étape 1) en un markdown "pivot" qui distingue proprement titres, code et prose, et extrait les images du cours condensé. Une réparation automatique des ligatures typographiques cassées (ex. "ﬁ", "ﬂ") est appliquée si nécessaire. Traite aussi la détection de formules mathématiques mal ordonnées par l'extraction PDF brute.

<a id="etape-3"></a>

### 3. `/rag-nottext` - Description des éléments non-textuels · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/rag-nottext "Lien vers la commande rag-nottext")

`/rag-nottext <pdf_condense_ou_document_id>`

Pour chaque image, bloc de code et formule d'affichage (déjà en LaTeX) produits à l'étape 2 : description en langage naturel, OCR/renommage adapté pour les images (classification formule mathématique vs image générale, LaTeX via pix2tex ou texte via tesseract, nom de fichier explicite), puis injection de cette description dans le markdown pivot, juste après l'élément. Un modèle d'embedding texte ne rapproche quasiment jamais une question en français d'un verbatim LaTeX, code ou image brut - vérifié empiriquement - donc sans cette étape, ce contenu reste invisible à la recherche vectorielle.

<a id="etape-4"></a>

### 4. `/rag-chunking` - Découpage en chunks · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/rag-chunking "Lien vers la commande rag-chunking")

`/rag-chunking <pdf_condense_ou_document_id>`

Découpe le markdown pivot enrichi en chunks d'environ 400 tokens (avec recouvrement), sans jamais couper un bloc de code, une image ou une formule au milieu. Pour un élément décrit par `/rag-nottext`, le texte réellement embeddé (calculé à l'étape suivante) ne retient que sa description en langage naturel - jamais le verbatim brut - pour ne pas diluer la similarité avec une question en français. Les sections structurelles (table des matières, sommaire, index, bibliographie...) sont exclues du découpage : elles restent dans `pivot.md` mais n'engendrent aucun chunk, donc rien n'est indexé, envoyé à l'extraction de concepts ni relié au graphe. Étape purement déterministe (basée sur le tokenizer réel du modèle d'embedding, `BAAI/bge-m3`), aucun appel à un modèle de langage.

<a id="etape-5"></a>

### 5. `/rag-index` - Indexation vectorielle · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/rag-index "Lien vers la commande rag-index")

`/rag-index <pdf_condense_ou_document_id>`

Calcule les embeddings de chaque chunk (modèle multilingue local `BAAI/bge-m3` via `sentence-transformers`, sans clé API externe) et les indexe dans une base vectorielle Chroma partagée entre tous les documents du corpus. Les chunks de texte "bruité" (motifs mal extraits d'un diagramme) sont filtrés automatiquement.

<a id="etape-6"></a>

### 6. `/rag-concepts` - Extraction des concepts · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/rag-concepts "Lien vers la commande rag-concepts")

`/rag-concepts <pdf_condense_ou_document_id>`

Pour chaque chunk indexable, un appel `claude -p` headless extrait 3 à 8 concepts significatifs (nom, forme canonique, type et définition courte `sense` : ce que le mot désigne dans ce passage, pour distinguer les homonymes d'un pdf à l'autre, par exemple `lambda` en Python ou en régularisation). Cette étape prépare la construction du graphe de connaissances de l'étape suivante.

<a id="etape-7"></a>

### 7. `/rag-graphe` - Construction du graphe de connaissances (GraphRAG) · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/rag-graphe "Lien vers la commande rag-graphe")

`/rag-graphe <pdf_condense_ou_document_id>`

Résout chaque concept extrait en comparant sa similarité d'embedding (forme canonique + définition) aux concepts déjà connus du graphe (commun à tout le corpus) :

- similarité ≥ 0.92 et concept déjà vu dans ce même document : fusion automatique avec un concept existant,
- similarité < 0.80 : nouveau concept,
- entre les deux, ou ≥ 0.92 vers un concept vu seulement dans d'autres pdfs : arbitrage par un appel `claude -p` dédié, sur les 3 concepts les plus proches, avec la définition, le pdf et un extrait du chunk de chaque côté.

C'est cette étape qui permet de repérer qu'un même concept est traité dans plusieurs pdfs différents - l'intérêt principal du GraphRAG par rapport à une recherche vectorielle seule.

Une fois le graphe du document terminé, une **consolidation** du graphe partagé (`rag-graphe/scripts/consolidate.py`, lancée par le skill, par lots) rattrape les doublons restants : les paires de concepts à similarité ≥ 0.80 sont jugées par `claude -p` et fusionnées si besoin, puis chaque concept reçoit pour forme canonique son nom le plus fréquent dans le corpus.

<a id="etape-8"></a>

### 8. `/rag-integrity` - Audit du graphe · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/rag-integrity "Lien vers la commande rag-integrity")

`/rag-integrity`

Hors pipeline et transversal au corpus, à lancer à la demande (par exemple après l'ajout d'un pdf). En deux étapes : `report.py` calcule de façon déterministe les métriques du graphe (volumes par pdf, hubs, alias suspects, fusions manquées ou à tort, doublons) et repère les cas ambigus avec des extraits de chunks réels ; puis `audit_lot.py` fait juger ces cas par `claude -p`, par lots. Les rapports, l'historique et le registre des décisions sont écrits sous `rag_data/audit/`. Cette commande ne fait qu'auditer l'intégrité du graphe RAG et ne modifie jamais rien.

<a id="etape-9"></a>

### 9. `/expressions-article` - Expressions à approfondir · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/expressions-article "Lien vers la commande expressions-article")

`/expressions-article <slug>` (ou `<numéro>`, ou `--all`)

Commande qui repère dans un article de `rag_data/content/work/` les expressions (méthodes, outils, concepts, métriques, acronymes) qui méritent un contenu dédié. Chacune est vérifiée dans la base graphe (existe-t-elle dans le corpus, et de quel type est-elle ?), puis dans les articles existants (déjà traitée, simplement mentionnée, ou absente). Le skill propose les expressions trouvées à la commande suivante `/create-content` .

<a id="etape-10"></a>

### 10. `/create-content` - Rédaction d'un article web · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/create-content "Lien vers la commande create-content")

`/create-content <expression>` (ex. `/create-content comment fonctionne une régression logistique ?`)

Cette commande exploite le corpus déjà ingéré pour rédiger **un article web pédagogique** (Markdown + frontmatter SEO + images) sur une expression donnée. Le RAG est la **seule source de faits** : Claude ne fait que le travail éditorial (angle, progression, pédagogie) et n'apporte jamais une affirmation technique tirée de ses connaissances générales. Ce que le corpus ne couvre pas est signalé dans le rapport final, jamais comblé de mémoire.

Le skill procède en 5 étapes, toujours en foreground :

1. **Constitution du dossier** - 5 à 8 sous-requêtes (définition, intuition, formule, apprentissage, code, interprétation, limites, voisins) passées à `gather.py`, qui appelle `retrieval.retrieve()`, fusionne et dédoublonne les chunks, puis écrit `dossier.md` / `dossier.json` et copie les images. Il mesure aussi la couverture multi-pdfs et repère les chunks à « signal distinctif » (chiffre précis, entité nommée) pour aider à produire un contenu non générique. Lecture seule, aucun appel à un modèle de langage.
2. **Conception** - lecture complète du dossier, choix d'une idée directrice, d'un fil conducteur concret et d'une progression du concret vers l'abstrait.
3. **Rédaction** de `article.md` selon une trame : accroche, l'essentiel en 30 secondes, intuition, formalisation, code, lecture des résultats, pièges, pour aller plus loin, à retenir. Tutoiement imposé, aucune longueur cible.
4. **Vérification** par `verify.py` (déterministe, bloquante) : code repris à l'identique du dossier, images et formules issues du dossier, citations de traçabilité `<!--src:Sxxx-->` valides, aucune fuite de la mécanique interne (« chunk », identifiants), structure du frontmatter, absence de vouvoiement. Elle émet aussi des avertissements (couverture non utilisée, paragraphes trop longs, variable de code possiblement non définie, légende d'image incohérente, faible part de matière distinctive).
5. **Relecture éditoriale** (accroche, fact-check, notation unique, code, légendes) puis rapport final : couverture, lacunes du corpus, décisions éditoriales et verdict commodity / non-commodity.

Sortie : `rag_data/content/work/<slug>/` (`article.md`, `dossier.md`, `dossier.json`, `images/`, `plan.md`), plus une ligne dans `rag_data/content/INDEX.md`. Le skill ne modifie jamais un autre contenu de `rag_data/content/work/` et n'écrit jamais dans les bases.

**Exemple de contenu crée** :

![](/images/contenu_cree_par_create_content.png) 

<a id="etape-11"></a>

### 11. `/modify-content` - Modification des blocs de code · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/modify-content "Lien vers la commande modify-content")

`/modify-content <slug>` (ou `<numéro>`, ou `--all`)

Cette commande retravaille les blocs de code d'un article produit par `/create-content` (publié ou non). Elle sauvegarde d'abord l'article, puis lit ses illustrations pour protéger les expressions qui y sont visibles : elles ne sont jamais traduites ni renommées.

- **Blocs de code** : chaque bloc est classé (python, fragment, REPL, Cypher, bash, JSON, YAML, prompt, sortie, texte, autre langage) puis traité selon son type : commentaires traduits, noms définis dans le code renommés en français, prompts entièrement traduits, langage indiqué sur les blocs qui n'en ont pas.
- **Texte autour** : il n'est retouché que lorsqu'il décrit une modification du code (légendes d'illustration comprises), sans jamais mentionner que le code a été modifié.
- **Contrôles** : l'article candidat est validé bloc par bloc, puis comparé à la sauvegarde. Il n'est écrit que si la comparaison est OK et si son contenu a changé.

Un article modifié repasse en « non publié ».

<a id="etape-12"></a>

### 12. `/optimize-content` - Optimisation de la lecture · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/optimize-content "Lien vers la commande optimize-content")

`/optimize-content <slug>` (ou `<numéro>`, ou `--all`)

Cette commande améliore la lecture d'un article modifié par `/modify-content` (publié ou non). Elle relit chaque titre, chaque paragraphe et chaque section comme le ferait un internaute (H1, premier paragraphe, bloc essentiel, sommaire, H2) et relève les problèmes d'impression humaine.

- **Réécriture** : seules les unités qui ont des problèmes (introduction, puis chaque section H2) sont réécrites, pour que les arguments d'une section s'enchaînent naturellement.
- **Présentation** : les paragraphes ciblés sont mis en forme (gras, petits titres, listes à puces, découpages), en vérifiant que les mots n'ont pas changé.
- **Protection** : l'article est sauvegardé dans `sauvegarde_avant_optimisation/` avant toute modification. Les blocs de code et les images ne sont jamais modifiés.

Un article optimisé repasse en « non publié ».

<a id="etape-13"></a>

### 13. `/publish-content` - Publication sur WordPress · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/publish-content "Lien vers la commande publish-content")

`/publish-content <slug>` (le slug est le nom du dossier sous `rag_data/content/work/`)

Cette commande envoie sur un site WordPress, via l'API REST, un article produit par `/create-content`. L'article est **toujours créé en brouillon** : aucune option ne permet de le publier directement, la mise en ligne se fait à la main dans WordPress.

- **Images** : chacune est uploadée avec son texte alternatif (celui de l'article), sa légende (la phrase qui suit l'image, retirée du corps pour éviter le doublon) et sa description détaillée issue du pipeline RAG. Aucun champ ne mentionne la source (pdf, section). Une image déjà présente dans la médiathèque (même nom de fichier) est réutilisée au lieu d'être ré-uploadée ; `--no-check-existing` force l'upload.
- **Contenu** : Markdown converti en HTML avec blocs image Gutenberg, commentaires de traçabilité `<!--src:...-->` retirés, titre, extrait (description SEO) et slug repris du frontmatter. Les formules LaTeX sont préservées et le shortcode `[latexpage]` ajouté pour le plugin QuickLaTeX du site.
- **Procédure** : toujours lancer d'abord `--dry-run` (rien n'est écrit sur le site, il affiche ce qui serait envoyé et quelles images seraient réutilisées), relire, puis relancer sans l'option.
- **Identifiants** : copier `.claude/skills/publish-content/scripts/.env.example` vers `.env` dans le même dossier et renseigner `WP_URL`, `WP_USER` et `WP_APP_PASSWORD` (mot de passe d'application WordPress, pas le mot de passe de connexion). Ce `.env` est exclu du dépôt via `.gitignore`.

**Exemple de contenu publié** :

![](/images/exemple_contenu_web_avec_create_content.png) 

<a id="etape-14"></a>

### 14. `/maillage` - Propositions de maillage interne · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/maillage "Lien vers la commande maillage")

`/maillage <slug>` (ou `<numéro>`, ou `--all`)

Cette commande construit une base vectorielle et un graphe Kuzu **à part** ( totalement indépendant de celles des cours condensés) sur les articles web crées. Pour chaque article crée, repère les expressions de son texte qui peuvent servir d'ancres vers les autres articles, puis fait relire chaque paire d'articles liée. Un rapport par article est écrit dans `rag_data/maillage/work/<slug>/`. Ne modifie aucun article et ne touche pas à WordPress. Tout se passe en local avec les articles crées en local avec la commande ` /create-content `

<a id="etape-15"></a>

### 15. `/publish-maillage` - Insertion des liens sur WordPress · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/publish-maillage "Lien vers la commande publish-maillage")

`/publish-maillage <slug>` (ou `<numéro>`, ou `--all`)

Cette commande insère dans l'article déjà en ligne sur WordPress les liens relatifs proposés par `/maillage`, à partir du rapport. Un dry-run est obligatoire d'abord, le contenu d'origine est sauvegardé avant écriture, et le statut du post ne change pas.

<a id="orchestrateur"></a>

### Orchestrateur : `/ragpipeline` · [🔗](https://github.com/paulromano371-SEO-IA/pipeline-rag-cours/tree/main/.claude/skills/ragpipeline "Lien vers la commande ragpipeline")

`/ragpipeline <chemin_vers_livre.pdf> [--from ETAPE] [--force]`

Enchaîne automatiquement les étapes d'ingestion 1 à 7 sur un pdf source, puis la consolidation du graphe. `--from` permet de reprendre le pipeline à une étape donnée (utile après une interruption), `--force` de relancer une étape déjà marquée comme terminée.

<a id="outils"></a>

## Outils d'analyse et d'exploration (`tools/`)

Scripts hors-pipeline pour explorer ou auditer le corpus déjà ingéré. Seuls `rename_concept.py` et `migrate_chunk_modalities.py` modifient les bases (voir leur description), les autres sont en lecture seule :

- **`analyze_embedder_candidates.py`** - mesure la longueur réelle du texte qui serait embeddé (par type de contenu et au niveau des chunks) pour plusieurs modèles d'embedding candidats, afin de choisir un couple tokenizer/modèle sur données mesurées plutôt que sur des specs génériques.
- **`analyze_retrieval_coverage.py`** - pour une requête donnée, compare la recherche vectorielle brute (top-k plat) à `retrieval.retrieve()` (section + expansion par concept via le graphe), et mesure si tout le contenu associé (formules, images, code) d'une section est effectivement remonté.
- **`retrieval.py`** - module de récupération combinant recherche vectorielle, expansion par section (fil d'ariane) et expansion par concept via le graphe (`retrieval.retrieve()`), utilisé par `rag_query.py` et `analyze_retrieval_coverage.py`.
- **`rag_query.py`** - interroge le RAG avec `retrieval.retrieve()` et affiche le résultat de façon lisible (regroupé par document puis section), pour une exploration manuelle rapide.
- **`rename_concept.py`** - change la forme canonique d'un concept du graphe (le nouveau nom doit déjà être un de ses alias ; `--dry-run` pour simuler). Modifie `rag_data/db/graph/`, à ne pas lancer pendant qu'une étape du pipeline tourne.
- **`migrate_chunk_modalities.py`** - migration ponctuelle qui ajoute `has_image` aux `chunks.json` et copie `has_formula` / `has_image` dans les métadonnées Chroma, sans ré-embedder ni toucher au graphe (simulation par défaut, `--apply` pour écrire ; la base d'origine est sauvegardée).

Le rapport de qualité du graphe, ancien `graph_quality_report.py`, est désormais le skill `/rag-integrity` (ci-dessus).

<a id="organisation-des-donnees"></a>

## Organisation des données

```
corpusdedepart/     PDF sources (pdfs d'origine)
corpuscondense/     cours condensés en français, PDF finaux 
rag_data/           toutes les données générées par le pipeline (chunks, embeddings,
                    base vectorielle Chroma, graphe Kuzu, audits, articles dans content/)
.claude/skills/     le code du pipeline (ce qui est versionné dans ce dépôt)
.claude/hooks/      garde-fous exécutés automatiquement par Claude Code (voir plus bas)
```

`corpusdedepart/`, `corpuscondense/` et `rag_data/` sont exclus du dépôt via `.gitignore` : ce sont des données volumineuses. Aucun des trois n'existe donc après un `git clone`.

- `corpuscondense/` et `rag_data/` sont créés automatiquement par le pipeline à la première exécution (`/cours-condense` puis les étapes suivantes) - rien à faire.
- `corpusdedepart/` n'est en revanche créé par aucun script : c'est l'emplacement conventionnel où déposer ses PDF sources (les pdfs complets à condenser). À créer manuellement (`mkdir corpusdedepart`) avant la première utilisation, puis y placer ses PDF avant de lancer `/cours-condense <chemin_vers_livre.pdf>` - ou, à défaut, passer directement le chemin du PDF où qu'il se trouve, sans utiliser ce dossier.

<a id="installation"></a>

## Installation

⚠️ **Windows uniquement.** Ce projet n'a été développé et testé que sous Windows - `requirements.txt` contient des paquets Windows-only (`win32_setctime`, `pyreadline3`), et les dépendances système ci-dessous (Tesseract, Visual C++ Build Tools) s'installent via `winget`. Aucune compatibilité macOS/Linux n'est garantie ni maintenue actuellement.

### Étape 0 - Récupérer le projet

Cloner (ou télécharger puis extraire) ce dépôt, puis se placer à sa racine (le dossier contenant `.claude/`, `requirements.txt`, ce `README.md`) - toutes les commandes des étapes suivantes s'exécutent depuis cet emplacement :

```bash
git clone https://github.com/paulromano371-SEO-IA/pipeline-rag-cours
cd pipeline-rag-cours
```

### Étape 1 - Visual C++ Build Tools (obligatoire AVANT l'étape 3)

`stringzilla` (dépendance de `pix2tex`) n'a pas de wheel précompilé pour Windows sur PyPI : `pip` compile ses sources localement à l'étape 3, ce qui échoue sans compilateur C++. Aucune commande du projet n'installe ce compilateur automatiquement - il faut le faire manuellement, et avant l'étape 3. Il faut supporter le standard **C++17** (n'importe quelle version de Visual Studio 2019+ ou les Build Tools 2022 conviennent, pas de version exacte à respecter) :

```bash
winget install --id Microsoft.VisualStudio.2022.BuildTools --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

(ou `winget install --id Microsoft.VisualStudio.2022.BuildTools` sans `--override` pour l'installeur graphique, puis cocher le workload **"Desktop development with C++"** manuellement)

### Étape 2 - Tesseract OCR (recommandée AVANT l'étape 3)

```bash
winget install --id UB-Mannheim.TesseractOCR
```

Installe le binaire dans `C:\Program Files\Tesseract-OCR\tesseract.exe` : c'est l'emplacement attendu par le code (`.claude/skills/rag-nottext/scripts/ocr_general.py`), pas besoin de l'ajouter manuellement au PATH ni de redémarrer le terminal. Les modèles de langue français/anglais sont déjà fournis dans `.claude/skills/rag-nottext/scripts/tessdata/` (le paquet winget n'inclut que l'anglais). Doit être fait avant de lancer `/rag-nottext`, qui l'utilise via `ocr_general.py` pour toute image du pipeline.

### Étape 3 - Environnement Python

```bash
python -m venv .venv-rag
.venv-rag/Scripts/python.exe -m pip install -r requirements.txt
```

<a id="exploitation"></a>

## Exploitation dans Claude Desktop

Une fois le dépôt cloné/téléchargé et l'installation (ci-dessus) terminée :

1. Ouvrir **Claude Desktop**, onglet **Code**.

2. Ouvrir ce dossier (`pipeline-rag-cours`, celui qui contient `.claude/`) comme répertoire de travail du projet.

3. Rien d'autre à configurer : dès que ce dossier est le répertoire de travail, Claude Code détecte automatiquement les skills sous `.claude/skills/` (visibles en tapant `/` dans la conversation) et applique les hooks de `.claude/settings.json` sans action manuelle.

4. Déposer le(s) pdf source(s) (PDF) dans `corpusdedepart/` (à créer si besoin, voir plus haut).

5. Lancer le pipeline directement dans la conversation Claude Code, par exemple :
   
   ```
   /ragpipeline
   ```
   
   ou étape par étape avec `/cours-condense`, `/rag-extraction`, etc. (voir « Les étapes en détail » plus haut).

Le venv Python (`.venv-rag/`) et Tesseract n'ont besoin d'être ni activés ni référencés manuellement : les scripts de chaque skill appellent directement `.venv-rag/Scripts/python.exe`. Un garde-fou (`_rag_lib/venv_guard.py`) relance automatiquement un script lancé par erreur avec le Python système, et un hook Claude Code (`.claude/hooks/block_system_python.py`) refuse ces commandes.

## Points d'attention techniques

- **Exécution en arrière-plan du pipeline RAG : bloquée automatiquement, pas seulement déconseillée.** Le hook `.claude/hooks/block_rag_background.py` refuse toute commande `run_in_background` référençant un script des étapes 1 à 7 - Claude ne peut donc pas violer cette règle par erreur. Pourquoi cette règle existe : plusieurs étapes appellent `claude -p` en interne, et des invocations concurrentes provoqueraient des timeouts ou des corruptions de la base partagée (Chroma, Kuzu) si le hook ne les empêchait pas.
- **Délégation de la lecture de `pivot.md` à un sous-agent : bloquée automatiquement, même logique.** Le hook `.claude/hooks/block_rag_extraction_subagent_read.py` refuse toute délégation à l'outil Agent de la lecture ou de la vérification de `pivot.md` (sortie de `/rag-extraction`) et de son rapport qualité/fidélité - même contrainte de déterminisme que ci-dessus.
- `rag_data/` centralise l'état de tout le corpus (base vectorielle et graphe uniques, communs à tous les documents) - ne jamais le supprimer, même partiellement.

<a id="licence"></a>

## Licence

Ce projet est distribué sous licence [Apache 2.0](LICENSE).

Copyright 2026 Paul Romano - [LinkedIn](https://www.linkedin.com/in/paulromano/)
