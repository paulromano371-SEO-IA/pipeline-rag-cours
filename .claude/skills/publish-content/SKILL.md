---
name: publish-content
description: >-
  Publie sur WordPress un article généré par /create-content
  (rag_data/content/work/<slug>/article.md + images/) : uploade chaque image avec
  son Texte alternatif, sa Légende et sa Description renseignés à partir du
  pipeline RAG, puis crée l'article en brouillon.
  Usage : /publish-content <slug> (ex. /publish-content comment-passer-en-python-de-la-programmation-par-fonction-a).
---

# /publish-content — Publication d'un article vers WordPress

`/publish-content <slug>` envoie sur WordPress, via l'API REST, un article
déjà produit par `/create-content` (dossier `rag_data/content/work/<slug>/`).
`<slug>` est le nom de ce dossier (identique au `slug` du frontmatter de
`article.md`). Si l'utilisateur invoque la commande sans `<slug>` (ou avec un
slug qui ne correspond à aucun dossier), lance le script sans argument (ou avec
`--list`) : c'est `scripts/Etape0_lister_a_publier.py` qui fait la sélection (lecture seule). Il affiche **une seule liste**, numérotée (`1.`, `2.`, ..., jamais à puces),
où chaque slug est suivi de son état entre parenthèses :

- `(publiable)` : colonne « Article publié » à Non dans `rag_data/content/INDEX.md` ET article modifié (`modification.json` avec `"modifie": true`, écrit par `/modify-content`) ET article optimisé (`optimisation.json` avec `"optimise": true`, écrit par `/optimize-content`) ;
- `(non publiable : …)` : colonne « Article publié » à Non dans `INDEX.md` mais il manque la modification et/ou l'optimisation.

Chaque ligne détaille toujours les deux conditions : `modifié` ou `non modifié`, `optimisé` ou `non optimisé` (ex. `(non publiable : modifié, non optimisé)`).

Seuls les articles `publiable` peuvent être publiés : refuse tout numéro ou slug `non publiable` (dis ce qui manque, ne lance pas le script de publication).

Recopie la sortie du script mot pour mot dans la session, hors bloc de code, sans phrase d'introduction (les critères de sélection et les effets de la publication sont écrits par le script en tête de sa sortie, avant la liste). Puis demande en texte libre :

- `ALL` : publie tous les articles `publiable` de la liste (dans l'ordre affiché) ;
- un numéro : publie un seul article (il doit être `publiable`).

Pas de boîte de dialogue.

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-content/scripts/Etape0_lister_a_publier.py"
```

`<racine_projet>` (utilisé partout ci-dessous) = le dossier qui contient
`.claude/` — **pas** `.claude/skills/publish-content/`. Localise-le en
remontant depuis l'emplacement de ce fichier SKILL.md jusqu'au premier
dossier parent qui contient `.claude/` ; ne suppose jamais un chemin fixe,
ce projet doit s'installer à n'importe quel endroit sur la machine de
n'importe quel utilisateur.

## Ce que fait la commande

Toute la logique est dans `scripts/publish_to_wordpress.py` de cette skill :

1. Lit `article.md` (frontmatter + corps) et `dossier.json` du dossier.
2. Pour chaque image référencée dans l'article :
   - **Texte alternatif** = le texte alt écrit dans l'article (déjà pensé
     pour l'accessibilité).
   - **Légende** (affichée sous l'image sur le site) = la phrase qui suit
     l'image dans l'article (« quoi regarder dedans ») — retirée du corps de
     l'article pour ne pas être dupliquée.
   - **Description** = la description technique détaillée du pipeline RAG
     (`dossier.json`). **Aucun champ (alt, légende, description) ne mentionne
     la source** (pdf, section) : elle n'est jamais publiée.
   - **Vérifie d'abord si l'image est déjà dans la médiathèque WP** : recherche
     par nom de fichier (`<nom>.png`, `<nom>-1.png` ajouté par WP en cas de
     doublon, `<nom>-scaled.png`). Le nom seul suffit : aucun téléchargement
     ni comparaison de contenu. Nom trouvé → **pas de re-upload** : le média
     existant est réutilisé (son ID et son URL vont dans le bloc image ; ses
     métadonnées WP existantes ne sont pas écrasées, l'alt/légende de
     l'article restent propres au bloc de ce post). Une image modifiée en
     local sous le même nom n'est donc pas ré-uploadée : utiliser
     `--no-check-existing` dans ce cas.
   - Sinon, uploade l'image sur WordPress avec ces trois champs déjà remplis.
3. Convertit le reste de l'article en HTML (blocs image Gutenberg pointant
   vers les images uploadées), retire les commentaires de traçabilité
   `<!--src:...-->`.
4. Crée le post WordPress **en brouillon** (titre, contenu, extrait =
   description SEO du frontmatter, slug). L'image mise en avant est
   `<slug>.png` (générée par `/create-content`, étape 6), uploadée avec ses
   trois champs toujours remplis (jamais de légende vide) : Texte alternatif
   = titre de l'article ; Légende =
   titre de l'article ; Description =
   description SEO du frontmatter (à défaut, le titre). Ce n'est jamais une image du corps : le
   thème l'affiche au-dessus du contenu, ce qui dupliquerait celle-ci. Si
   `<slug>.png` est absent, l'article est créé sans image mise en avant
   (avertissement).

**Formules LaTeX** : préservées telles quelles ($...$ et $$...$$, protégées
du rendu Markdown pour que backslashes et underscores ne soient pas
altérés), avec le shortcode `[latexpage]` ajouté en tête du post si
l'article en contient un peu — c'est ce qu'attend le plugin WP QuickLaTeX
(installé sur le site) pour les rendre. Le script distingue les vraies
formules des montants en euros/dollars à la française (« 1 000 $ ») grâce à une règle simple de ce corpus : un `$` de formule n'a jamais d'espace collé
à l'intérieur (`$X$`, jamais `$ X $` ni `X $`).

## Prérequis

Fichier `.env` dans **ce même dossier** (`.claude/skills/publish-content/scripts/`,
à côté de `publish_to_wordpress.py` et de `.env.example`) — copie de
`.env.example`, jamais commis — avec `WP_URL`, `WP_USER`, `WP_APP_PASSWORD`
(mot de passe d'application WordPress, créé dans Utilisateurs > Profil >
Mots de passe d'application — pas le mot de passe de connexion). Le script
le cherche à cet emplacement précis (`ENV_PATH` = le dossier du script
lui-même, calculé dynamiquement, jamais en dur) — peu importe où le projet
est installé. S'il manque, le script s'arrête en expliquant quoi renseigner.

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

**Vérifier WordPress avant tout** : la présence de la trace locale
`rag_data/content/published/<slug>.json` ne dit rien de fiable, elle peut
manquer alors que l'article est en ligne. Le dry-run (étape suivante) interroge
WordPress par slug : s'il trouve un post, il affiche « Post existant trouvé
(ID …, statut …) : mise à jour ». Dans ce cas, ne propose que la **mise à jour**
de ce post, jamais un brouillon séparé. Annonce-le en tête de ta réponse
(« déjà en ligne : ID, statut, URL ») et demande confirmation avant la
publication réelle. Si WordPress ne trouve aucun post, annonce « absent » et
suis le flux normal (création en brouillon).

Toujours en foreground, bloquant jusqu'à complétion — jamais via
`run_in_background` ni aucun mécanisme async, et jamais deux commandes du
pipeline en parallèle. **Chaque commande est lancée avec
`timeout: 600000`** (600 s, le maximum en foreground) : le délai par défaut de
120 s fait basculer la commande en arrière-plan, ce qui est interdit. Techniquement imposé par un hook `PreToolUse` sur `Bash`
(`.claude/hooks/block_rag_background.py`, voir `.claude/settings.json`), qui
refuse tout `run_in_background: true` sur une commande référençant un script
d'un skill du projet. Voir `/ragpipeline`, section « Pourquoi le foreground ».

**Interdiction de déléguer à un sous-agent** (outil `Agent`) la lecture ou la
vérification des sorties de ce skill : elle se fait directement, dans le même
tour de conversation, jamais « pour économiser du contexte ».

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-content/scripts/publish_to_wordpress.py" "<slug>" --dry-run
```

Commence **toujours** par `--dry-run` : affiche pour chaque image le texte
alternatif/légende/description qui seraient envoyés, et un résumé du post,
sans rien écrire sur le site (la détection des images déjà présentes reste
active en lecture seule : le dry-run indique quelles images seraient
réutilisées et lesquelles seraient uploadées, avec le décompte final).
Relis-le avec l'utilisateur avant d'enchaîner. `--no-check-existing`
désactive la détection et force l'upload de toutes les images.

Une fois confirmé par l'utilisateur, relance sans `--dry-run` :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-content/scripts/publish_to_wordpress.py" "<slug>"
```

**ALL** : publie les articles `publiable`, **un par un**, dans l'ordre exact de la
liste affichée (les lignes `non publiable` sont ignorées, l'ordre est conservé). Pas de dry-run pour ALL. Claude fait la boucle dans la conversation, article par article, comme `/create-content` :

1. Reprend les slugs retenus de la liste affichée, dans l'ordre, sans en changer.
2. Pour chaque slug, dans l'ordre : annonce `## Article k/K — <slug>` (k = numéro
   dans la liste, K = nombre total), puis lance le script **avec ce slug seul**
   (sans `--all`), au premier plan, `timeout: 600000` :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-content/scripts/publish_to_wordpress.py" "<slug>"
```

3. Relaie la sortie brute de cet article, puis attend 2 s (`sleep 2` dans un appel
   Bash séparé) avant l'article suivant.
4. Si la sortie contient `ECHEC` ou une erreur HTTP, relaie la ligne d'échec et
   **passe au suivant** : la série ne s'arrête pas.
5. Une fois tous les articles traités, affiche un bilan : nombre de réussites,
   liste des slugs en échec.

Jamais deux appels en parallèle, jamais `run_in_background`. Relancer ALL
reprend les articles sans trace de publication (la liste les exclut déjà).

Le script crée toujours l'article en **brouillon** — il n'existe aucune
option pour le publier en ligne directement, par choix délibéré de
l'utilisateur : la mise en ligne se fait à la main, dans WordPress.

**Trace de publication** : après chaque création réussie (hors `--dry-run`),
le script écrit `rag_data/content/published/<slug>.json`. Contenu, 6 champs :
`folder`, `title`, `wp_post_id`, `wp_status` (`draft`), `url` (lien du brouillon),
`date` (date de création du post WordPress, `AAAAMMJJ-HHMMSS`). Le fichier est
écrasé si l'article est republié.

Le script passe aussi la colonne « Article publié » de la ligne du slug dans `rag_data/content/INDEX.md` à « Oui ».

**Relaie intégralement la sortie brute du script** (codes HTTP, IDs media,
lien du post créé). En cas d'erreur HTTP (code hors 200/201), le script
affiche le corps de la réponse WordPress et s'arrête : ne relance pas
aveuglément, diagnostique avec l'utilisateur (identifiants, permissions,
plugin manquant...).
