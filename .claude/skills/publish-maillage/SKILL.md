---
name: publish-maillage
description: >-
  Applique sur WordPress le maillage interne proposé par /maillage : insère
  dans l'article source déjà en ligne les liens relatifs
  (<a href="/blog/maths/..." title="ancre">ancre</a>) sur les ancres du rapport
  rag_data/maillage/work/<slug>/<slug>.json. Dry-run obligatoire d'abord,
  sauvegarde du contenu d'origine avant écriture, statut du post inchangé.
  Usage : /publish-maillage <slug> (ex. /publish-maillage
  a-quoi-ca-sert-d-inverser-une-matrice), /publish-maillage --all, ou
  /publish-maillage sans argument pour choisir dans la liste.
---

# /publish-maillage — Application du maillage sur WordPress

`/publish-maillage <slug|--all>` prend le rapport produit par `/maillage` (`rag_data/maillage/work/<slug>/<slug>.json`) et insère ses liens dans l'article **en ligne** sur WordPress (API REST). `<slug>` est le nom d'un dossier de `rag_data/content/work/`. `--all` traite toute la liste donnée par `scripts/Etape0_lister_a_publier.py` (voir « ALL » plus bas) : lance d'abord ce script, affiche la liste, puis exécute la boucle ALL sans redemander quoi traiter. Si l'argument est `publiable`, lance le même script avec cet argument (`... Etape0_lister_a_publier.py publiable`) : la liste est filtrée aux articles au Status WP `publish` avec au moins 1 lien, le reste est identique. Si l'utilisateur invoque la commande sans `<slug>` (ou avec un slug qui ne correspond à aucun dossier), lance `scripts/Etape0_lister_a_publier.py` : c'est lui qui fait la sélection (lecture seule). Il affiche **une seule liste**, numérotée (`1.`, `2.`, ..., jamais à puces), où chaque slug est suivi de son nombre de liens entre parenthèses. Un article est dans la liste si :

- son maillage est généré : `rag_data/maillage/work/<slug>/<slug>.json` et `<slug>.md` existent ;
- l'article est publié : le fichier `rag_data/content/published/<slug>.json` existe ;
- aucun lien n'est encore posé : pas de `rag_data/maillage/published/<slug>.json` contenant un lien posé ;
- l'article est publié sur WordPress en status `draft` ou `publish`.

Les articles dont le rapport propose `[0 lien(s)]` sont listés aussi : le script de publication les refuse ensuite (« la publication du maillage ne peut pas se faire car 0 lien »), et la boucle ALL passe au suivant.

**Recopie la sortie du script mot pour mot dans le texte de ta réponse**, hors de tout bloc de code et sans phrase d'introduction : d'abord les critères de sélection et ce qui change après publication, puis la liste, ligne par ligne, sans rien résumer ni tronquer (toutes les lignes, jusqu'à la dernière). Le bloc Bash replié ne suffit pas, l'utilisateur ne le voit pas. N'ajoute aucun commentaire ni « anomalie » sur la sortie : l'écart entre `NB_A_PUBLIER` (articles publiables) et le nombre de lignes (liste complète, brouillons et `[0 lien(s)]` compris) est voulu. Ensuite seulement, demande en texte libre :

- `ALL` : traite toute la liste (dans l'ordre affiché) ;
- un numéro : traite un seul article.

Pas de boîte de dialogue.

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-maillage/scripts/Etape0_lister_a_publier.py"
```

`<racine_projet>` (utilisé partout ci-dessous) = le dossier qui contient `.claude/` — **pas** `.claude/skills/publish-maillage/`. Localise-le en remontant depuis l'emplacement de ce fichier SKILL.md jusqu'au premier dossier parent qui contient `.claude/` ; ne suppose jamais un chemin fixe, ce projet doit s'installer à n'importe quel endroit sur la machine de n'importe quel utilisateur.

## Ce que fait la commande

Toute la logique de pose est dans `scripts/publish_maillage.py` de cette skill (un seul article par appel) :

1. Lit le rapport JSON (ancre, URL cible, phrase de contexte de chaque lien) et retrouve le post WordPress par son slug (dernier segment de l'URL du rapport). Si le rapport ne contient **aucun lien**, le script affiche « AUCUN LIEN À PUBLIER » et s'arrête : aucun appel WordPress, aucune sauvegarde, aucune trace.
2. Pour chaque lien, cherche l'ancre dans le **texte visible** du post, sans tenir compte de la casse ni des accents, en mots entiers ; le texte d'origine de la page est conservé. Parmi plusieurs occurrences, il retient celle dont le paragraphe ressemble le plus à la phrase de contexte du rapport.
3. Insère `<a href="<chemin relatif>" title="<texte de l'ancre>">…</a>`. Le href est **relatif** : le domaine est retiré (`/blog/maths/le-coefficient-de-determination/`).
4. **Ne devine jamais** : le lien est ignoré et signalé quand l'ancre est introuvable, quand le paragraphe ne correspond pas au contexte, ou quand le post pointe **déjà** vers cette page (un seul lien par URL cible ; le script est donc relançable sans doublon). L'ancre est **toujours aplatie** (rendu identique pour tous les liens) : les balises qu'elle contient sont retirées, avec leurs jumelles hors de l'ancre (ex. `mémoire <strong>paramétrique</strong>`), ainsi qu'une mise en forme `<strong>/<em>/<b>/<i>` qui n'enveloppe que l'ancre (`<em>retriever</em>`). Signalé « balises de l'ancre retirees » au dry-run. Une mise en forme qui entoure plus que l'ancre (`<strong>La recherche hybride</strong>`) est conservée.
5. N'insère **jamais** dans : un lien existant, un titre (h1–h6), un bloc de code, une légende d'image, une formule LaTeX, un commentaire ou un attribut HTML.
6. Sans `--dry-run` : sauvegarde le contenu d'origine dans `rag_data/maillage/backup/<slug-wp>-<date>.html`, met à jour le contenu du post (le **statut n'est pas modifié**), relit le contenu enregistré pour vérifier que chaque lien y est, écrit la trace dans `rag_data/maillage/published/<slug>.json`, puis régénère `rag_data/maillage/INDEX.md` : la colonne « Liens publiés » de l'article passe à Oui (`etape3_links.py --index`).

Pour annuler : recoller le contenu du fichier de sauvegarde dans l'éditeur du post (mode HTML), ou demander de le restaurer via l'API.

## Prérequis

Un rapport `/maillage` pour l'article, et le `.env` de `/publish-content` (`.claude/skills/publish-content/scripts/.env` : `WP_URL`, `WP_USER`, `WP_APP_PASSWORD`). S'il manque, le script s'arrête en expliquant quoi renseigner.

## Interpréteur Python

Tout script de ce skill se lance **uniquement** avec `"<racine_projet>/.venv-rag/Scripts/python.exe"`, jamais avec `python`/`py` (Python système). Techniquement imposé par un hook `PreToolUse` sur `Bash` et `PowerShell` (`.claude/hooks/block_system_python.py`, voir `.claude/settings.json`). Voir `/ragpipeline`, section « Interpréteur Python ».

## Exécution

Toujours en foreground, bloquant jusqu'à complétion — jamais via `run_in_background` ni aucun mécanisme async, et jamais deux commandes du pipeline en parallèle. **Chaque commande est lancée avec `timeout: 600000`** (600 s, le maximum en foreground) : le délai par défaut de 120 s fait basculer la commande en arrière-plan, ce qui est interdit (hook `.claude/hooks/block_rag_background.py`). Voir `/ragpipeline`, section « Pourquoi le foreground ».

**Interdiction de déléguer à un sous-agent** (outil `Agent`) la lecture ou la vérification des sorties de ce skill : elle se fait directement, dans le même tour de conversation.

Commence **toujours** par `--dry-run` : il lit le post en ligne (lecture seule), affiche pour chaque lien le HTML inséré avec son contexte avant/après, les liens ignorés et pourquoi, puis le bilan. N'écrit rien.

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-maillage/scripts/publish_maillage.py" "<slug>" --dry-run
```

**Recopie intégralement la sortie brute du script dans le texte de ta réponse** (pas seulement dans le bloc Bash replié).

- Si la sortie contient « AUCUN LIEN À PUBLIER » ou « REFUS » (0 lien, ou Status WP différent de `publish`) : il n'y a rien à poser. Ne demande pas de confirmation et ne lance pas la pose.
- Sinon, demande confirmation à l'utilisateur. Le post en ligne étant modifié directement, ne lance jamais la commande sans `--dry-run` avant son feu vert. Une fois confirmé :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-maillage/scripts/publish_maillage.py" "<slug>"
```

Relaie là encore la sortie complète (codes HTTP, chemin de la sauvegarde, bilan). En cas d'erreur HTTP, le script affiche le corps de la réponse WordPress et s'arrête : ne relance pas aveuglément, diagnostique avec l'utilisateur.

**ALL** (réponse `ALL`, ou argument `--all`) : traite les articles de la liste affichée, **un par un**, dans l'ordre exact de la liste. Claude fait la boucle dans la conversation, article par article, comme `/create-content` :

1. Reprend les slugs de la liste affichée, dans l'ordre, sans en changer.
2. Pour chaque slug, dans l'ordre : annonce `## Article k/K — <slug>` (k = numéro dans la liste, K = nombre total), puis lance la pose **avec ce slug seul**, sans `--dry-run` et sans demander de confirmation (pas de dry-run pour ALL) :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/publish-maillage/scripts/publish_maillage.py" "<slug>"
```

3. **Obligatoire, pour CHAQUE article, avant de lancer le suivant** : écris dans le texte de ta réponse (hors bloc Bash replié « Ran 1 shell command », que l'utilisateur ne voit pas) la sortie brute complète du script, copiée mot pour mot dans un bloc de code, dans l'ordre où le script l'a produite : d'abord le détail du traitement (`=== slug ===`, URL source, nombre de liens, ligne `GET` avec son code HTTP, `Post #…`, **chaque lien `[n/N]` avec sa ligne `POSE` ou `IGNORE` et son contexte avant/après**, `Bilan …`), puis la fin (chemin de la sauvegarde, ligne `POST` avec son code HTTP, `Statut du post`). Même rendu que pour un seul article. Cette copie est mot pour mot : ne la résume pas, ne la reformule pas, ne la tronque pas. Si la sortie indique « AUCUN LIEN À PUBLIER » ou « REFUS », copie-la aussi et passe à l'article suivant sans l'étape 4.
4. **Une fois la pose terminée**, juste après cette copie, écris pour cet article ce récapitulatif, en 4 puces, dans ce format exact (pas de commentaire en plus) :
   - `Posés : N liens.`
   - `Ignoré : « ancre », car <motif donné par le script>.` (une puce par lien ignoré ; `Ignorés : aucun.` s'il n'y en a pas)
   - `Trace : rag_data/maillage/published/<slug>.json est écrite. La ligne de l'article dans INDEX.md indique « Liens publiés : Oui ».`
   - `Vérification : OK, chaque lien posé a été relu dans le contenu enregistré par WordPress.` (le script n'écrit rien quand tout est présent ; si la sortie contient une ligne `ATTENTION`, recopie-la à la place et signale le problème)
   Ce n'est qu'après avoir écrit ce texte que tu passes à l'article suivant : retour à l'étape 2.
5. En cas d'erreur HTTP sur un article, arrête la boucle et diagnostique avec l'utilisateur avant de continuer.
6. Une fois la liste terminée, affiche un bilan : slugs posés, slugs sans lien à publier, slugs refusés ou en échec.

Jamais deux appels en parallèle, jamais `run_in_background`, jamais de pose sur plusieurs articles à la fois. Relancer la commande reprend les articles sans lien posé (la liste exclut déjà ceux dont la colonne « Liens publiés » est à Oui).

**Trace de pose** : après chaque pose réussie (hors `--dry-run`), le script écrit `rag_data/maillage/published/<slug>.json` (liens, statut posé ou ignoré avec son motif, sauvegarde associée) et régénère `rag_data/maillage/INDEX.md`.
