---
name: maillage
description: >-
  Propose le maillage interne d'un article publié de rag_data/content/work/ :
  repère les expressions de son texte qui peuvent servir d'ancres vers les
  autres articles, à partir d'une base ChromaDB et d'un graphe Kuzu à part.
  Un rapport par article dans rag_data/maillage/work/<slug>/. Ne modifie
  aucun article ni WordPress : il lit seulement les adresses publiques des
  articles.
  Usage : /maillage (liste les articles publiés sans rapport),
  /maillage <slug>, /maillage <numéro>, /maillage --all.
---

# /maillage — Propositions de maillage interne

`<racine_projet>` = le dossier qui contient `.claude/` (le remonter depuis ce SKILL.md).
Tous les scripts sont dans `<racine_projet>/.claude/skills/maillage/scripts/` et se lancent **uniquement** avec `"<racine_projet>/.venv-rag/Scripts/python.exe"` (jamais `python` ni `py`, imposé par un hook).

`/maillage <slug|numéro|--all>` produit, pour chaque article source, la liste
des liens internes possibles vers les autres articles de `rag_data/content/work/`.
`<slug>` est le nom d'un dossier de `rag_data/content/work/` ; un numéro désigne le
n-ième dossier dans l'ordre alphabétique (`1` = le premier) ; `--all` traite
tous les articles **publiés sans rapport de maillage** (même filtre que la liste ci-dessous ; un article non publié n'est jamais traité par `--all`). 

## Règles de la commande

- **Les listes sont produites par un script**, jamais par Claude : c'est `etape0_lister.py`.
- **Les scripts ne contiennent aucune logique de `--all`** : la boucle est dans cette consigne.
- **Jamais de traitement par lot** : les articles de `--all` sont traités **un par un**, chacun affiché avant le suivant.
- **Présentation des sorties** : voir la section « Présentation selon l'environnement ».
- **Foreground uniquement**, jamais `run_in_background`, jamais deux scripts du pipeline en parallèle.
- **Pas de sous-agent** pour lire ou vérifier les sorties de cette commande.
- Commande **en lecture seule** sur les articles : appliquer les liens relève de `/publish-maillage`.

## Présentation selon l'environnement

Les calculs, les scripts et les codes de sortie ne changent jamais. Seule la façon
de présenter le résultat dépend de l'environnement, que tu connais par tes
instructions système.

**Si tu tournes dans l'application Claude Desktop (onglet Code)** :

- Recopie intégralement la sortie de chaque script dans ta réponse (texte markdown
  brut, sans bloc de code), avant d'appeler le script suivant.
- Affiche le rapport final `rag_data/maillage/work/<slug>/<slug>.md` dans ta réponse.
- Si la liste de l'étape 0 est vide, recopie la ligne et arrête-toi, sans `wrap_up`.

**Si tu tournes dans Claude Code (terminal)** :

- Recopie intégralement la sortie de chaque script dans ta réponse (texte markdown
  brut, sans bloc de code), avant d'appeler le script suivant, comme en Desktop.
- Affiche le rapport final `rag_data/maillage/work/<slug>/<slug>.md` dans ta réponse,
  comme en Desktop, et indique son chemin.
- En cas de code 2, cite le message d'erreur exact.
- Si la liste de l'étape 0 est vide, recopie la ligne et arrête-toi.

Dans les deux cas : aucune question supplémentaire hors de la question unique de
l'étape 0, et aucune modification du contenu des articles.

## Interpréteur Python

Tout script de ce skill se lance **uniquement** avec
`"<racine_projet>/.venv-rag/Scripts/python.exe"`, jamais avec `python`/`py`
(Python système). Techniquement imposé par un hook `PreToolUse` sur `Bash` et
`PowerShell` (`.claude/hooks/block_system_python.py`, voir
`.claude/settings.json`), qui refuse toute commande lançant un script de
`.claude/skills/*/scripts/` ou `tools/` avec `python`/`py`. Voir `/ragpipeline`,
section « Interpréteur Python ». `<racine_projet>` = le dossier contenant
`.claude/`.

## Exécution

Toujours en foreground, bloquant jusqu'à complétion — jamais via
`run_in_background` ni aucun mécanisme async, et jamais deux commandes du
pipeline en parallèle. Techniquement imposé par un hook `PreToolUse` sur `Bash`
(`.claude/hooks/block_rag_background.py`, voir `.claude/settings.json`), qui
refuse tout `run_in_background: true` sur une commande référençant un script
d'un skill du projet. Voir `/ragpipeline`, section « Pourquoi le foreground ».

**Interdiction de déléguer à un sous-agent** (outil `Agent`) la lecture ou la
vérification des sorties de ce skill : elle se fait directement, dans le même
tour de conversation, jamais « pour économiser du contexte ».

## Étape initiale — État des lieux (avant toute action, à chaque lancement)

Cette étape se lance **avant** l'étape 0, sans exception. Elle ne fait que lire.

Lance, dans cet ordre :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/maillage/scripts/etape1_build_index.py" --status
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/maillage/scripts/etape0_lister.py"
```

Puis fais deux retours clairs, en français simple :

1. **Ce qui a déjà été fait** : nombre d'articles dont l'index et les concepts sont complets (sur le total), état du graphe (à jour ou à reconstruire), nombre de paires, nombre d'articles publiés qui ont déjà un rapport de maillage. Pour ce dernier point, écris exactement la phrase « Rapports de maillage : X articles publiés sur Y ont un rapport de maillage » (X = publiés avec rapport, Y = total des publiés) ; ne l'abrège pas en « Rapports : X articles publiés, X avec rapport », trop ambigu.
2. **Ce qui reste à faire** : étape 1 (index, concepts, graphe) à terminer ou non, étape 2 (paires) à relancer ou non, nombre d'articles publiés sans rapport, avec leur liste.

Ne lance aucun autre script ici, n'appelle pas l'API, ne modifie aucun fichier. Une fois ces deux retours affichés, passe à l'étape 0bis.

## Étape 0bis — Lister (sans argument, ou slug inconnu)

Lance :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/maillage/scripts/etape0_lister.py"
```

- Si la sortie est la ligne « Aucun article publié n'est sans rapport de maillage (M articles publiés sur N ont un rapport de maillage). », **recopie-la et arrête-toi** : pas de question, pas de `--all`, pas de slug.
- Sinon, recopie la sortie du script **mot pour mot** (critères de sélection, effets après maillage, puis liste numérotée), hors de tout bloc de code, sans phrase d'introduction, ajoute en dernière entrée « N+1. Tous les articles publiés sans rapport (`--all`) » (N = nombre d'entrées de la liste), puis pose **une seule question** : lequel traiter (numéro, slug ou `--all`). Ne devine pas.

## Étape 1

Lance :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/maillage/scripts/etape1_build_index.py"
```

## Étape 2

Lance :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/maillage/scripts/etape2_pairs.py"
```

## Étape 3

Lance :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/maillage/scripts/etape3_links.py" "<slug|numéro>"
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/maillage/scripts/etape3_links.py" --all
```

**Présentation (Desktop ; pour Claude Code, voir « Présentation selon l'environnement ») :** rien ne doit rester caché dans les blocs Bash repliés. Après l'affichage des paires, exécute les scripts un par un et, **après CHAQUE appel** (`etape1_build_index.py`, puis `etape2_pairs.py`, puis chaque lancement de `etape3_links.py`), recopie dans le texte de ta réponse la sortie complète du script, telle quelle, sans la résumer, **avant** de passer à l'appel suivant. Les scripts n'impriment ni avertissement ni barre de chargement : leur sortie brute est lisible, ne la filtre pas. Ne renvoie jamais l'utilisateur vers le bloc Bash (« voir ci-dessus », « sortie ci-dessus »). Pour `etape2_pairs.py` (une ligne par source), recopie toutes les lignes.

**Affiche le résultat à la fin (Desktop ; dans Claude Code, donne le chemin du rapport).** Quand `etape3_links.py` a terminé pour un article
(sortie « N liens retenus »), lis `rag_data/maillage/work/<dossier>/<dossier>.md` et affiche son contenu **dans le texte de ta réponse**, en markdown rendu : ce sont les
liens proposés, avec ancre, cible, preuve, section et phrase de contexte, puis
les cibles lues sans lien. Pour `--all`, affiche à la fin le tableau de
`rag_data/maillage/INDEX.md` et indique où sont les rapports.

## Ce que font les scripts

Tout vit à part du RAG des pdf : `rag_data/maillage/db/vector/` (Chroma,
collection `articles`) et `rag_data/maillage/db/graph/` (Kuzu). 

1. **`etape1_build_index.py`** — pour chaque article : chunking (frontmatter et
   marqueurs `<!--src:...-->` retirés), index Chroma, extraction des concepts par
   chunk (`claude -p`, cache par hash du texte), puis graphe de concepts. La
   résolution d'entités est : (a) fusion automatique ≥ 0,92 même entre articles
   (`document_id=None`), car tous traitent d'IA/ML ; (b) arbitrages « même concept ou
   non » jugés **en lots de 20 paires** par appel au lieu d'une paire par appel
   (accord de 98 % avec le jugement paire par paire, `--calibrate N`), par tours
   de simulation en mémoire jusqu'à ce que toutes les décisions soient en cache.
   Contrôle d'intégrité Kuzu à la fin. Les embeddings des mentions sont mis en
   cache sur disque. Option `--status` : avancement, ne modifie rien.
2. **`etape2_pairs.py`** — classe, pour chaque source, les cibles qui traitent EN
   PROFONDEUR de concepts que la source mentionne. Un concept est *central* dans
   une cible s'il figure dans ≥ 3 de ses chunks (≥ 2 s'il est dans son titre ou
   un H2) : une notion citée une fois ne crée aucune paire. Score pondéré par la
   rareté du concept (idf) ; doublons non fusionnés rattrapés par similarité
   d'embedding. Écrit `rag_data/maillage/pairs/` (dont `centralite.json`, pour
   auditer ce que le graphe pense de chaque article).
3. **`etape3_links.py`** — un appel `claude -p` par paire retenue : le LLM lit la
   source et la cible EN ENTIER et propose au plus 2 ancres ; il doit citer un
   passage exact de la cible prouvant que son sujet central est celui de l'ancre.
   **Jamais d'ancre dans un titre** (règle SEO : pas de lien dans les balises H) :
   les titres `#` à `######` et le **Sommaire** (étiquette `**Sommaire**` + sa liste
   de liens) ne sont jamais proposés au LLM comme texte à lier. Les blocs **FAQ**
   (questions en gras et réponses) ne sont **jamais** exclus. L'ancre est un groupe nominal ou un infinitif avec son complément qui NOMME le sujet (« évaluer un RAG »). Les sections « À retenir », « L'essentiel en 30 secondes » et la FAQ sont du texte comme un autre : une ancre qui s'y trouve est valable, même seule occurrence du sujet. Le code
   vérifie que l'ancre et la citation existent mot pour mot. Un second appel, **indépendant**, vérifie pour chaque lien que l'ancre NOMME le sujet de la page cible (et non une composante, un outil ou un chapitre). Le code tranche enfin entre pages sœurs (adéquation puis score de paire) et applique les quotas : **règle absolue, un seul lien par URL cible** (deux liens d'une même source vers la même page sont interdits), 2 liens max par paragraphe, jamais deux fois la même ancre. Zéro lien est une réponse normale : le rappel est volontairement modeste, la précision visée haute.

## Traiter un article (slug, numéro ou `--all`)

Pour un slug ou un numéro (`N` = numéro du dossier dans l'ordre alphabétique de `rag_data/content/work/`) :

1. `etape1_build_index.py` (index et graphe, incrémental ; code 3 = relancer la même commande).
2. `etape2_pairs.py` (paires source → cibles, incrémental).
3. `etape3_links.py <slug|numéro> --show-pairs` : **recopie** toute la sortie (à partir de `## N. titre`) dans ta réponse. Aucun appel LLM.
4. Si les paires ont pu changer (article ajouté ou modifié, réglage changé), relance `etape2_pairs.py` puis `etape3_links.py <slug|numéro> --show-pairs`, et indique « N → M cibles » ou « inchangées ». Enchaîne sans demander.
5. `etape3_links.py <slug|numéro>` : appels LLM, un par paire, puis critique. **Code 3 = temps écoulé** : relancer exactement la même commande jusqu'à un code 0 ou 2.
6. Recopie la sortie de chaque lancement, puis lis `rag_data/maillage/work/<slug>/<slug>.md` et affiche son contenu (liens proposés : ancre, cible, preuve, section, contexte ; puis cibles lues sans lien).

Pour `--all` : lance d'abord `etape0_lister.py --slugs` (un slug par ligne). Pour **chaque** slug, dans l'ordre, exécute les étapes 1 à 2 une seule fois au début, puis pour chaque slug les étapes 3 et 5-6 **l'une après l'autre**, en affichant chaque résultat avant de passer au suivant. Si la liste est vide, le message de l'étape 0 suffit.

## Interpréteur, codes de sortie

- Code 0 : terminé. Code 1 : erreur d'usage, ou WordPress injoignable (aucune adresse récupérée). Code 2 : bloquant, lire le message et le signaler.
- Code 3 : travail partiel (progression en cache), relancer la même commande.

## Sorties (dans `rag_data/maillage/`)

- `work/<slug>/<slug>.md` : rapport lisible. `work/<slug>/<slug>.json` : mêmes liens, exploitables (`target`, `target_url`, `anchor`, `section`, `context`, `adequation`, `preuve_cible`, `reason`) + `cibles_examinees`.
- `work/<slug>/usage.jsonl`, `totaltoken.jsonl` : journal des appels Claude de l'article.
- `usage.jsonl`, `totaltoken.jsonl` (racine) : appels partagés du graphe.
- `INDEX.md` : un tableau, une ligne par article (colonnes Oui/Non lues sur le disque, dont « Liens publiés » écrit par `/publish-maillage`).
- `pairs/` : paires par source. `db/`, `work/` : bases et caches, ne rien y supprimer à la main.

## Structure des scripts

- `commun.py` : chemins, modèle (`claude-haiku-5-5`) et effort (`medium`), appel `claude -p` unique (`appel_claude`, via `_claude_code_client_systemfile`), utilitaires.
- `etape0_lister.py` : liste des articles publiés sans rapport (`--slugs` pour la boucle `--all`).
- `etape1_build_index.py` : chunks, index Chroma, concepts, graphe.
- `etape2_pairs.py` : paires source → cibles.
- `etape3_links.py` : liens d'un article (`--show-pairs`, `--index`).
- `lib/` : sous-étapes (`journal.py` journal des appels, `article.py` lecture du texte, `liens.py` proposition, critique, validation, quotas, `rapport.py` rapports et index, `graphe_outils.py` outils du graphe).
- `prompts/` : prompts des appels Claude (`etape3_proposition.md`, `etape3_critique.md`).
