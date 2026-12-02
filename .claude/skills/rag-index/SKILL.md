---
name: rag-index
description: >-
  Embedde et indexe les chunks (produits par /rag-chunking) dans la base
  vectorielle locale (Chroma).
  Usage: /rag-index [<pdf_condense_ou_document_id>] (sans argument : liste les pdf à indexer).
  Cinquième étape du pipeline RAG.
---

# /rag-index — Étape 5 du pipeline RAG

Embedde chaque chunk (modèle multilingue local via sentence-transformers,
aucune clé API) et l'indexe dans une base Chroma partagée entre tous les
documents du corpus.
Les chunks de bruit non textuel (motifs de hachures mal extraits d'un
diagramme) sont exclus — critère exact (`_rag_lib/quality.py`,
`is_noise_text`) : un chunk d'au moins 60 caractères dont moins de 30% des
caractères non-espace sont alphabétiques. Script déterministe, aucun appel
LLM.

## Sans argument : lister les pdf

Lance, en premier plan :

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/rag-index/scripts/lib/lister_a_indexer.py"
```

Liste les pdf de `corpuscondense/` prêts pour `/rag-index` : `chunking`
à `done` dans `status.json`, et `indexation_vectorielle` pas encore `done`.
Lecture seule.

Recopie la sortie du script **mot pour mot**, **hors de tout bloc de code**, sans phrase d'introduction : d'abord les critères de sélection et ce qui change après indexation, puis la liste (en Markdown numéroté, avec les noms exacts). La question vient ensuite.

- **Sans `--all`** : attends le choix de l’utilisateur :
  - **Numéro** : relance la liste pour avoir l’état à jour, puis prends le pdf portant ce numéro. Numéro absent : signale-le et redemande.
  - **Nom** : cherche le pdf dans `corpuscondense/` (insensible à la casse, correspondance exacte ou sous-chaîne unique). Zéro ou plusieurs correspondances : signale-le et redemande.
- **Avec `--all`** : Traite les pdf de la liste **un par un, dans l’ordre**. Annonce chaque pdf en une ligne (numéro, nom, `document_id`), puis, une fois la liste épuisée, affiche un tableau récapitulatif : une ligne par pdf, avec son verdict et son `document_id`.

Le pdf choisi se traite ensuite avec le PDF `corpuscondense/<nom>.pdf` (ou son `document_id`) comme argument, décrit ci-dessous.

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

**Note (base Chroma partagée).** Vérifié empiriquement : deux processus qui
initialisent en même temps un `PersistentClient` Chroma sur un dossier de base
**pas encore créé** entrent en course sur la création du schéma SQLite
(`InternalError: table collections already exists`, puis un client corrompu
dans le processus perdant). Une fois la base déjà initialisée par un premier
run, des invocations concurrentes sur des documents différents n'ont pas
reproduit l'erreur dans nos tests — mais rien ne garantit cette absence de
risque à plus grande échelle.

```bash
"<racine_projet>/.venv-rag/Scripts/python.exe" "<racine_projet>/.claude/skills/rag-index/scripts/run.py" "<pdf_condense_ou_document_id_ou_dossier_de_travail>"
```

Options : `--force`.

## Prérequis

`rag_data/work/<document_id>/chunks.json` doit exister (produit par `/rag-chunking`).

## Idempotence

Sans `--force` : si `status.json` contient déjà
`{"indexation_vectorielle": {"status": "done"}}`, le script ne fait rien —
quel que soit l'état réel de la base Chroma. Contrairement à
`/rag-chunking`/`/rag-extraction`, cette vérification ne s'accompagne
d'aucun contrôle d'existence d'un fichier de sortie (il n'y en a pas, la
sortie vit dans la base partagée) : si la base Chroma est supprimée ou
corrompue mais que `status.json` dit encore `done`, le script sautera son
travail à tort, sans que rien ne le détecte.

Avec `--force` (ou lors d'un premier passage) : un ré-import du même
`document_id` **remplace** entièrement ses chunks existants dans la base —
les anciennes entrées de ce document sont d'abord supprimées, puis les
nouvelles insérées, pour qu'un document réindexé avec moins de chunks
qu'auparavant ne laisse jamais d'entrées périmées orphelines (comportement
vérifié : sans cette suppression préalable, un simple upsert ne retire
jamais les ids qui ne sont plus fournis).

## Sortie

Base vectorielle persistée dans `<racine_projet>/rag_data/db/vector/`
(**base UNIQUE, commune à tout le corpus** — chaque document y ajoute ses
chunks sans écraser les autres, jamais une base par pdf). Le `document_id`
stable (calculé à l'extraction, stocké dans `meta.json`) identifie ce
document dans la base. `status.json` mis à jour.

## Critère de sortie exploitable

Ni `/rag-concepts` ni `/rag-graphe` ne lisent la base vectorielle — vérifié
dans leur code, ils ne dépendent que de `chunks.json`/`concepts.json`.
L'indexation n'est donc le prérequis mécanique d'aucune étape suivante du
pipeline : elle est exploitable uniquement pour une recherche/retrieval
directe via `vector_store.search()`, au moment où l'utilisateur interroge le
RAG — pas comme condition de blocage avant d'enchaîner sur `/rag-concepts`.

## Après exécution

Affiche un résumé structuré : titre court ("Indexation terminée —
`<nom du document>`"), puis synthèse chiffrée (nombre de chunks indexés,
nombre de chunks ignorés comme bruit, nom du modèle d'embedding utilisé —
`BAAI/bge-m3`). Le nombre de chunks ignorés comme bruit est un filtrage
volontaire, pas un défaut.

**Contrôles** (`_rag_lib/checks.py`) :

- **Entrée** (code `1` si échec) : `chunks.json` valide et non vide,
  `/rag-chunking` terminé, `document_id` cohérent avec `meta.json`, au moins
  un chunk indexable.
- **Sortie** (code `2` et étape `failed` si échec) : le nombre de chunks
  présents dans Chroma pour ce `document_id` doit être **exactement** égal au
  nombre attendu (chunks moins bruit), et une requête de test (le premier
  chunk indexable, réinterrogé par son propre embedding) doit le retrouver
  en premier — le modèle est déjà en cache dans ce process, pas de
  rechargement.
- **Faux « déjà fait »** : sans `--force`, un `status.json` à `done` n'est
  plus cru sur parole — le comptage Chroma est vérifié, et si la base ne
  contient pas le document, le script le signale et réindexe.

Le `document_id` affiché est réutilisé tel quel par `/rag-graphe` — ne le
recalcule jamais manuellement, il est dérivé automatiquement du même
fichier `pivot.md`.
