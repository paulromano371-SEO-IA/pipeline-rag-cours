# Copyright 2026 Paul Romano
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Socle commun de /optimize-content : chemins, appels claude, index et trace de publication.

Chaque étape LLM fait un appel `claude -p` (Haiku 5.5, effort moyen). L'article d'origine est passé
dans `system` : tous les appels d'un même article partagent donc le même préfixe (cache). Chaque appel
est journalisé dans rag_data/content/work/<slug>/usage.jsonl.

Sauvegarde avant optimisation : rag_data/content/work/<slug>/sauvegarde_avant_optimisation/article.md
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(next(p for p in _Path(__file__).resolve().parents if (p / ".claude" / "skills" / "_rag_lib").is_dir()) / ".claude" / "skills" / "_rag_lib"))
import venv_guard  # noqa: F401

import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Sortie en UTF-8 quelle que soit la console : sinon les accents arrivent cassés dans l'application (cp1252 lu comme UTF-8).
for _flux in (sys.stdout, sys.stderr):
    _flux.reconfigure(encoding="utf-8", errors="replace")

import paths
from _claude_code_client_systemfile import ClaudeCodeCallError, run_claude_code

MODEL = "claude-haiku-5-5"
EFFORT = "medium"
TIMEOUT_S = 600
PAUSE_S = 30  # pause avant de relancer un appel `claude -p` en échec technique (pas de seuil d'essais)

SAUVEGARDE = "sauvegarde_avant_optimisation"  # sous-dossier de sauvegarde de l'article d'origine

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
CATEGORIES_PATH = Path(__file__).resolve().parent / "categories.json"  # liste vivante, enrichie par le modèle
CONTENT_DIR = paths.RAG_DATA_DIR / "content"
CONTENT_INDEX = CONTENT_DIR / "INDEX.md"
PUBLISHED_DIR = CONTENT_DIR / "published"  # traces : published/<slug>.json


TERMES_PATH = Path(__file__).resolve().parent / "termes_conserves.json"  # termes non traduits, enrichie par le modèle


def charger_termes() -> list[dict]:
    """Termes conservés (anglicismes et acronymes du domaine) : [{terme, type, definition}]. Lue à chaque exécution."""
    return json.loads(TERMES_PATH.read_text(encoding="utf-8"))


def texte_termes() -> str:
    """Liste des termes conservés, telle qu'elle est injectée dans les prompts."""
    return "\n".join(f"- `{t['terme']}` ({t['type']}) : {t['definition']}" for t in charger_termes())


def ajouter_termes(nouveaux: list[dict]) -> list[str]:
    """Ajoute à termes_conserves.json les termes qui n'existent pas encore. Renvoie les termes ajoutés."""
    existants = charger_termes()
    connus = {t["terme"].lower() for t in existants}
    ajoutes = []
    for t in nouveaux:
        if t["terme"].lower() not in connus:
            existants.append({"terme": t["terme"], "type": t["type"], "definition": t["definition"]})
            connus.add(t["terme"].lower())
            ajoutes.append(t["terme"])
    if ajoutes:
        TERMES_PATH.write_text(json.dumps(existants, ensure_ascii=False, indent=1), encoding="utf-8")
    return ajoutes


def charger_categories() -> list[dict]:
    """Catégories de problèmes connues : [{nom, definition}]. Lue à chaque exécution, donc à jour."""
    return json.loads(CATEGORIES_PATH.read_text(encoding="utf-8"))


def noms_categories() -> list[str]:
    return [c["nom"] for c in charger_categories()]


def texte_categories() -> str:
    """Liste des catégories, telle qu'elle est injectée dans les prompts."""
    return "\n".join(f"- `{c['nom']}` : {c['definition']}" for c in charger_categories())


def ajouter_categories(nouvelles: list[dict]) -> list[str]:
    """Ajoute à categories.json les catégories qui n'existent pas encore. Renvoie les noms ajoutés."""
    existantes = charger_categories()
    connus = {c["nom"] for c in existantes}
    ajoutees = []
    for c in nouvelles:
        if c["nom"] not in connus:
            existantes.append({"nom": c["nom"], "definition": c["definition"]})
            connus.add(c["nom"])
            ajoutees.append(c["nom"])
    if ajoutees:
        CATEGORIES_PATH.write_text(json.dumps(existantes, ensure_ascii=False, indent=1), encoding="utf-8")
    return ajoutees


def dossier_contenu(slug: str) -> Path:
    return CONTENT_DIR / "work" / slug


def dossier_travail(slug: str) -> Path:
    """Fichiers intermédiaires de l'optimisation. Rien n'y écrase l'article avant l'étape 4."""
    return dossier_contenu(slug) / "travail_optimisation"


def sauvegarder_article(slug: str) -> Path:
    """Copie article.md dans sauvegarde_avant_optimisation/article.md, avant toute modification.
    Ne remplace jamais une sauvegarde existante : elle garde l'état d'origine de l'article."""
    source = dossier_contenu(slug) / "article.md"
    cible = dossier_contenu(slug) / SAUVEGARDE / "article.md"
    if not cible.exists():
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_bytes(source.read_bytes())
    return cible


def article_modifie_par_modify(slug: str) -> bool:
    """Vrai si /modify-content a modifié l'article (modification.json avec « modifie » à true).
    Seul un article modifié par /modify-content peut être optimisé."""
    chemin = dossier_contenu(slug) / "modification.json"
    return chemin.exists() and json.loads(chemin.read_text(encoding="utf-8")).get("modifie") is True


def article_optimise(slug: str) -> bool:
    """Vrai si /optimize-content a déjà optimisé l'article (optimisation.json présent)."""
    return (dossier_contenu(slug) / "optimisation.json").exists()


def article_totalement_optimise(slug: str) -> bool:
    """Vrai si l'optimisation est complète : optimisation.json présent avec « optimise » à true (écrit par l'étape 5).
    Sert uniquement à filtrer la liste de /optimize-content : seuls les articles non totalement optimisés y figurent."""
    chemin = dossier_contenu(slug) / "optimisation.json"
    return chemin.exists() and json.loads(chemin.read_text(encoding="utf-8")).get("optimise") is True


def statut_publication(slug: str) -> str:
    """Deux états seulement : « publié » si la trace de publication existe, sinon « jamais publié »."""
    return "publié" if article_publie(slug) else "jamais publié"


def nettoyer_execution_incomplete(slug: str) -> None:
    """Ne supprime rien : ni le travail déjà fait, ni la sauvegarde. Si optimisation.json est absent et que la
    sauvegarde existe, rétablit article.md depuis la sauvegarde, qui reste en place."""
    dossier = dossier_contenu(slug)
    if (dossier / "optimisation.json").exists():
        return
    original = dossier / SAUVEGARDE / "article.md"
    if original.exists():
        (dossier / "article.md").write_bytes(original.read_bytes())


def lancer_etape(nom_script: str, slug: str) -> int:
    """Relance automatiquement une étape précédente qui manque, avec le même interpréteur Python.
    Renvoie son code de sortie. Permet de ne jamais s'arrêter sur une étape non faite."""
    chemin = Path(__file__).resolve().parent / nom_script
    print(f"  [relance automatique] {nom_script} {slug}")
    return subprocess.run([sys.executable, str(chemin), slug], check=False).returncode


def texte_source(slug: str) -> str:
    """Texte de référence : l'original sauvegardé par l'étape 4, sinon article.md tel qu'il est."""
    original = dossier_travail(slug) / "article_original.md"
    chemin = original if original.exists() else dossier_contenu(slug) / "article.md"
    return chemin.read_text(encoding="utf-8")


def load_prompt(nom: str) -> str:
    return (PROMPTS_DIR / nom).read_text(encoding="utf-8")


def statut(numero: str, ok: bool, detail: str) -> None:
    print(f"[étape {numero}] {'OK' if ok else 'ÉCHEC'} — {detail}")


def pop_force() -> bool:
    """Retire `--force` de sys.argv (pour que le contrôle d'arguments de l'étape reste simple)."""
    if "--force" in sys.argv:
        sys.argv.remove("--force")
        return True
    return False


def contenus_disponibles() -> list[str]:
    """Slugs des contenus de rag_data/content/work/ (publiés ou non), triés par nom."""
    racine = CONTENT_DIR / "work"
    if not racine.is_dir():
        return []
    return sorted(p.name for p in racine.iterdir() if p.is_dir() and (p / "article.md").exists())


def titre_article(slug: str) -> str:
    texte = (dossier_contenu(slug) / "article.md").read_text(encoding="utf-8")
    front = re.match(r"^---\n(.*?)\n---", texte, re.S)
    if front:
        for ligne in front.group(1).splitlines():
            if ligne.startswith("title:"):
                return ligne.partition(":")[2].strip().strip('"')
    return slug


def article_publie(slug: str) -> bool:
    return (PUBLISHED_DIR / f"{slug}.json").exists()


def _log_usage(slug: str, etape: str, essai: int, meta: dict) -> None:
    ligne = {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "api", "etape": etape, "article": slug, "essai": essai, **meta,
    }
    chemin = dossier_contenu(slug) / "usage.jsonl"
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def appel(slug: str, etape: str, system: str, user_text: str, parse):
    """Appel `claude -p` + validation par `parse(raw)`, jusqu'à obtenir une réponse valide. Aucun seuil d'essais.
    `parse` lève ValueError si la réponse est inexploitable : le motif est renvoyé au modèle au tour suivant,
    qui corrige sa réponse. Un échec technique de `claude -p` est relancé après une pause de PAUSE_S secondes."""
    derniere = ""
    essai = 0
    while True:
        essai += 1
        meta: dict = {}
        texte = user_text
        if derniere:
            texte += f"\n\nTentative précédente refusée : {derniere}\nCorrige ton résultat en conséquence."
        try:
            raw = run_claude_code(system, texte, model=MODEL, timeout=TIMEOUT_S, meta=meta, effort=EFFORT)
        except ClaudeCodeCallError as exc:
            derniere = f"appel claude -p en échec : {exc}"
            print(f"  [{etape}] essai {essai} : {derniere} (nouvel essai dans {PAUSE_S} s)", file=sys.stderr)
            time.sleep(PAUSE_S)
            continue
        _log_usage(slug, etape, essai, meta)
        try:
            return parse(raw)
        except ValueError as exc:
            derniere = str(exc)
            print(f"  [{etape}] essai {essai} refusé : {derniere}", file=sys.stderr)


def marquer_non_publie(slug: str) -> bool:
    """INDEX.md : « Article publié » passe de Oui à Non pour `slug`. Renvoie False si la ligne est absente.
    La colonne Slug est comparée cellule par cellule : le tableau est aligné par des espaces."""
    if not CONTENT_INDEX.exists():
        return False
    lignes = CONTENT_INDEX.read_text(encoding="utf-8").splitlines()
    trouve = False
    for i, ligne in enumerate(lignes):
        cellules = ligne.split("|")
        if ligne.startswith("| 20") and len(cellules) >= 3 and cellules[2].strip() == f"`{slug}`":
            # dernière colonne de données « Article publié », largeur conservée
            cellules[-2] = " Non".ljust(len(cellules[-2]))
            lignes[i] = "|".join(cellules)
            trouve = True
    if trouve:
        CONTENT_INDEX.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return trouve


def ajouter_ligne_non_publiee(slug: str, texte_article: str) -> None:
    """Crée la ligne de `slug` dans INDEX.md (« Article publié » = Non) quand elle est absente.
    Les lignes de données restent triées par date, la plus récente en premier."""
    meta: dict[str, str] = {}
    front = re.match(r"^---\n(.*?)\n---", texte_article, re.S)
    if front:
        for ligne in front.group(1).splitlines():
            cle, sep, val = ligne.partition(":")
            if sep:
                meta[cle.strip()] = val.strip().strip('"')

    def cell(valeur: str) -> str:
        return str(valeur).replace("|", "\\|").replace("\n", " ")

    nouvelle = (f"| {datetime.now().strftime('%Y-%m-%d %H:%M')} | `{slug}` | {cell(meta.get('title', slug))} "
                f"| {cell(meta.get('level', ''))} | {cell(meta.get('reading_time', ''))} | Non |")
    existantes = CONTENT_INDEX.read_text(encoding="utf-8").splitlines() if CONTENT_INDEX.exists() else []
    entete = [l for l in existantes if not l.startswith("| 20")]
    if not entete:
        entete = ["# Index des contenus", "", "| Mis à jour | Slug | Titre | Niveau | Lecture (min) | Article publié |",
                  "|---|---|---|---|---|---|"]
    donnees = [l for l in existantes if l.startswith("| 20")] + [nouvelle]
    donnees.sort(key=lambda l: l.split("|")[1].strip(), reverse=True)
    entete = [re.sub(r"Contenus créés : \*\*\d+\*\*", f"Contenus créés : **{len(donnees)}**", l) for l in entete]
    CONTENT_INDEX.parent.mkdir(parents=True, exist_ok=True)
    CONTENT_INDEX.write_text("\n".join(entete + donnees) + "\n", encoding="utf-8")


def retirer_publication(slug: str) -> bool:
    """Supprime la trace rag_data/content/published/<slug>.json si elle existe."""
    chemin = PUBLISHED_DIR / f"{slug}.json"
    if chemin.exists():
        chemin.unlink()
        return True
    return False
