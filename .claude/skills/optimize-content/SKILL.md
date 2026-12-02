---
name: optimize-content
description: >-
  Optimise la lecture d'un article modifié par /modify-content (publié ou non).
  Analyse chaque titre, chaque paragraphe et chaque section comme le ferait un
  internaute (H1, premier paragraphe, bloc essentiel, sommaire, H2), relève les
  problèmes d'impression humaine, puis réécrit unité par unité pour que les
  arguments d'une section s'enchaînent. Sauvegarde l'article dans
  sauvegarde_avant_optimisation/ avant toute modification. Blocs de code et
  images ne sont jamais modifiés. Un article optimisé repasse en « non publié ».
  Usage : /optimize-content [<slug>|<numéro>].
---

# /optimize-content — Optimisation de la lecture d'un article

## Interpréteur Python

Tout script de ce skill se lance **uniquement** avec `"<racine_projet>/.venv-rag/Scripts/python.exe"`, jamais avec `python`/`py` (Python système). Techniquement imposé par un hook `PreToolUse` sur `Bash` et `PowerShell` (`.claude/hooks/block_system_python.py`). `<racine_projet>` = le dossier contenant `.claude/`.

## Exécution

Toujours en foreground, bloquant jusqu'à complétion, jamais en `run_in_background`, jamais deux étapes en parallèle. **Chaque commande d'étape est lancée avec `timeout: 600000`.** 

**Interdiction de déléguer à un sous-agent** la lecture ou la vérification des sorties de ce skill.

Relaie **intégralement la sortie brute** de chaque script à l'utilisateur, sans la résumer.

## Sans argument : lister les contenus

Lance d'abord (timeout 600000) :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape0_selection.py"
```

Recopie la sortie du script **mot pour mot** dans la réponse, hors de tout bloc de code : les deux titres en gras (« **Critères de sélection** (un contenu doit remplir les trois) : » et « **Après optimisation d'un article** : ») avec leurs puces, en gardant les noms de fichiers et chemins entre accents graves comme dans le script `-`, jamais numérotées, sans reformuler, résumer, fusionner ni supprimer aucune ligne, sans phrase d'introduction. Puis demande à l'utilisateur : « Voulez-vous afficher : 1) la liste des articles modifiés ou 2) la liste des articles non modifiés ? ». Attends sa réponse.

- Choix 1 (modifiés) :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape0_selection.py" --modifies
```

- Choix 2 (non modifiés) :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape0_selection.py" --non-modifies
```

Liste uniquement les articles choisis qui ne sont pas totalement optimisés (`optimisation.json` absent ou « optimise » différent de true), avec leur statut de publication. Présente la liste dans la réponse, en Markdown numéroté, **hors de tout bloc de code**, avec les slugs exacts et les statuts. Ne lance aucune autre étape.

Pour optimiser un article de la liste choisie, l'utilisateur tape son numéro : ajoute `--non-modifies` à la commande de l'étape 0 si la liste choisie était la liste 2.

**Avec `--all`** : Traite les pdf de la liste **un par un, dans l’ordre**. Annonce chaque pdf en une ligne (numéro, nom, `document_id`), puis, une fois la liste épuisée, affiche un tableau récapitulatif : une ligne par pdf, avec son verdict et son `document_id`.

## Avec argument : optimiser un article

`<slug>` ou `<numéro>` de la liste. Lance, dans l'ordre, chaque étape, sans t'arrêter pour demander l'avis de l'utilisateur. Aucun seuil d'essais : les étapes qui font appel au modèle recommencent jusqu'à obtenir une réponse valide. Aucun statut bloquant : tout problème relevé est corrigé.

### Étape 0 — Résoudre le contenu (sans appel claude)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape0_selection.py" "<slug|numéro>"
```

### Étape 0b — Sauvegarde (sans appel claude)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape0b_sauvegarde.py" "<slug>"
```

Copie `article.md` dans `sauvegarde_avant_optimisation/article.md`. Une sauvegarde existante n'est jamais écrasée.

### Étape 1 — Découverte de catégories puis analyse (appels claude)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape1_analyse.py" "<slug>"
```

1. **Découverte** : un appel sur l'article entier cherche des problèmes qui n'entrent dans aucune catégorie connue. Les nouvelles catégories sont ajoutées à `scripts/categories.json` (résultat dans `decouverte.json`).
2. **Analyse** : un appel par unité (préambule, puis une par section H2). Chaque problème reçoit une catégorie de la liste à jour et une correction suggérée (`travail_optimisation/analyse.json`).

La liste des catégories n'est jamais figée dans le prompt : elle est lue dans `categories.json` à chaque exécution.

### Étape 2 — Réécriture unité par unité (appel claude : une par unité qui a des problèmes)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape2_reecriture.py" "<slug>"
```

Une unité sans problème relevé à l'étape 1 est reprise telle quelle, sans appel. Une unité avec problèmes est réécrite par claude. Blocs de code et images sont protégés par des jetons et remis à l'identique. Les commentaires `<!--src:...-->` doivent rester exactement les mêmes. Résultat dans `travail_optimisation/reecriture/`.

Si une réponse ne respecte pas ces règles, le motif est renvoyé au modèle, qui recommence sans limite d'essais.

### Étape 2c — Mesure des paragraphes (sans appel claude)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape2c_mesure.py" "<slug>"
```

Compare chaque paragraphe réécrit à l'étape 2 avec le paragraphe d'origine qui lui correspond. Un paragraphe « nouveau » (ajouté par la réécriture) ou « allongé » (plus de mots qu'à l'origine) est à rejuger. Le script compte seulement, il ne juge jamais la lourdeur. Résultat dans `travail_optimisation/mesure/`.

### Étape 2d — Rejugement (appel claude : par unité qui a des paragraphes à rejuger)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape2d_rejugement.py" "<slug>"
```

Le modèle juge les paragraphes signalés à l'étape 2c avec les catégories de présentation de `scripts/categories.json` (celles marquées `"type": "presentation"`). Il ne réécrit rien. Résultat dans `travail_optimisation/rejugement/`.

### Étape 2b — Phase de présentation (appel claude : par unité qui a un paragraphe à mettre en forme)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape2b_presentation.py" "<slug>"
```

Ne traite que les paragraphes ciblés : ceux qui portent un problème de présentation à l'étape 1, et ceux que l'étape 2d a signalés. Le modèle ajoute gras, petits titres (8 mots maximum), listes à puces et découpages. Le script vérifie ensuite que les mots n'ont pas changé, que les jetons et les commentaires `<!--src:...-->` sont intacts, et qu'aucun encadré « À retenir » n'a été créé ni supprimé. Résultat dans `travail_optimisation/presentation/`.

### Étape 3 — Assemblage et vérification (sans appel claude)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape3_verification.py" "<slug>"
```

Assemble `article_candidat.md` à partir des unités mises en forme (étape 2b). Cette étape ne bloque jamais : les contrôles ont déjà été faits unité par unité aux étapes 2 et 2b.

### Étape 4 — Écriture de `article.md` (sans appel claude)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape4_ecriture.py" "<slug>"
```

Écrit `article.md` si le contenu a changé. L'original reste dans `travail_optimisation/article_original.md`.

### Étape 5 — `optimisation.json` et index (sans appel claude)

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/optimize-content/scripts/etape5_publication.py" "<slug>"
```

Elle écrit en local : `optimisation.json` et `optimisation.md` à la racine de l'article (le `.md` montre, unité par unité, les problèmes relevés puis le texte avant et après), « Article publié » à Non dans `rag_data/content/INDEX.md`, et suppression de la trace locale `published/<slug>.json`. Publish-content relira alors l'article comme « à publier », sans rien publier. `modification.json` n'est jamais touché. Ne fait rien si l'article n'a pas changé.

Pour refaire une étape déjà faite, ajoute `--force` à la fin de sa commande (étapes 1 et 2).

## Règles

- Les blocs de code ne sont jamais modifiés. Les lignes d'image non plus.
- Les commentaires `<!--src:...-->` ne sont jamais perdus ni inventés.
- Les termes conservés (anglicismes et acronymes du domaine IA) restent tels quels. Leur liste est dans `scripts/termes_conserves.json`, lue à chaque exécution, et enrichie automatiquement par l'étape 1.
- Un exemple non tiré du corpus est présenté comme fictif ou illustratif, jamais comme un fait.
- Le texte ne cite jamais un livre, un pdf ni un ouvrage, et ne mentionne jamais une modification.
- Avant toute modification, `article.md` est copié dans `sauvegarde_avant_optimisation/article.md`. Cette sauvegarde n'est jamais supprimée.
- Une étape dont le résultat manque est relancée automatiquement par l'étape suivante (étapes 2, 3 et 4). Seules les erreurs d'utilisation (argument inconnu, article non modifié par /modify-content) s'arrêtent.
- Les articles modifiés par /modify-content (`modification.json` avec `"modifie": true`) et les articles non modifiés peuvent tous être optimisés. La liste sans argument n'affiche que les articles non totalement optimisés : un article dont `optimisation.json` contient `"optimise": true` n'y figure plus. Le numéro désigne un article de cette liste filtrée. Un article déjà optimisé reste optimisable en le désignant par son slug : l'optimisation précédente est alors remise à zéro.
- La commande sans argument propose le choix 1 (modifiés) ou 2 (non modifiés) et affiche les articles non totalement optimisés avec leur statut de publication : « publié » ou « jamais publié ».
- Un article optimisé reçoit `optimisation.json`, passe à « Article publié : Non » dans `rag_data/content/INDEX.md`, et sa trace locale `rag_data/content/published/<slug>.json` est supprimée.
- Pas de sous-agent.
