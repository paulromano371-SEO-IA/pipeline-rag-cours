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
"""Étape 5 de /optimize-content : optimisation.json et index, après l'écriture de article.md (étape 4).

Usage : etape5_publication.py <slug>
Cette étape n'appelle jamais WordPress. Elle écrit uniquement en local, seulement si l'article a changé :
- optimisation.json à la racine du slug (modification.json, écrit par /modify-content, n'est jamais touché) ;
- optimisation.md à la racine du slug : pour chaque unité, problèmes relevés, puis texte avant et après ;
- « Article publié » passe à Non dans rag_data/content/INDEX.md ;
- trace locale rag_data/content/published/<slug>.json supprimée. Publish-content relira alors l'article
  comme « à publier », et ne le publiera que si on le lance.
Codes de sortie : 0 OK, 2 échec.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import difflib
import json
import re
import sys
from datetime import datetime

from commun import (ajouter_ligne_non_publiee, dossier_contenu, dossier_travail, marquer_non_publie,
                    retirer_publication, statut, texte_source)
from sections import separer_frontmatter, unites


_RE_SRC_FIN = re.compile(r"\s*(<!--src:[^>]*-->)\s*$")
_DEBUT_SURLIGNAGE = '<span style="background-color:#fbbfbc">'


def _surligner_ligne(ligne: str) -> str:
    """Entoure le texte d'une ligne modifiée d'une balise <span> colorée. Le marqueur de liste et le
    commentaire <!--src:...--> restent en dehors. Titres et lignes vides : inchangés."""
    m = _RE_SRC_FIN.search(ligne)
    corps, fin = (ligne[:m.start()], ligne[m.start():]) if m else (ligne, "")
    marque = re.match(r"^(\s*(?:[-*]|\d+\.|>)?\s*)", corps).group(1)
    texte = corps[len(marque):].strip()
    if not texte or texte.startswith("#"):
        return ligne
    return f"{marque}{_DEBUT_SURLIGNAGE}{texte}</span>{fin}"


def _surligner_apres(avant: str, apres: str) -> str:
    """Surligne uniquement les lignes de « après » qui ne figurent pas à l'identique dans « avant »."""
    a, b = avant.split("\n"), apres.split("\n")
    sortie = []
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        for ligne in b[j1:j2]:
            sortie.append(ligne if tag == "equal" else _surligner_ligne(ligne))
    return "\n".join(sortie)


def ecrire_optimisation_md(slug: str, detail: list, unites_reecrites: int, date: str) -> None:
    """Écrit optimisation.md : pour chaque unité, les problèmes relevés puis le texte avant et après.
    Lecture seule des données déjà calculées : ne touche à rien d'autre."""
    lignes = [
        f"# Optimisation de `{slug}`",
        "",
        f"Date : {date}  ",
        f"Unités réécrites : {unites_reecrites} sur {len(detail)}",
        "",
    ]
    for d in detail:
        # Le préambule n'a pas de titre H2 : on le nomme pour que le fichier reste lisible.
        titre = d["titre"] or "Préambule (début de l'article)"
        lignes += [f"## {titre}", ""]
        if not d["modifiee"]:
            lignes += ["Unité inchangée.", ""]
            continue
        if d["problemes"]:
            lignes += ["**Problèmes relevés :**", ""]
            for p in d["problemes"]:
                lignes.append(f"- [{p['categorie']}] « {p['element']} » : {p['explication']}")
            lignes.append("")
        # La ligne de titre de l'unité est déjà affichée au-dessus : on ne la répète pas dans avant/après.
        sans_titre = lambda texte: "\n".join(texte.split("\n")[1:]).strip() if texte.startswith("#") else texte
        avant = sans_titre(d["avant"])
        apres = sans_titre(d["apres"])
        lignes += ["### Avant", "", avant, "", "### Après", "", _surligner_apres(avant, apres), ""]
    (dossier_contenu(slug) / "optimisation.md").write_text("\n".join(lignes), encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage : etape5_publication.py <slug>", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()

    original = texte_source(slug)
    actuel = (dossier_contenu(slug) / "article.md").read_text(encoding="utf-8")
    if actuel == original:
        statut("5", True, "article non modifié : index et optimisation.json laissés tels quels")
        return 0

    # Détail unité par unité : texte avant, texte après, problèmes relevés à l'étape 1.
    # Ajouté pour que optimisation.json garde la trace complète de ce qui a été optimisé.
    # « Après » = la version assemblée dans article.md (étape 3, issue de la phase de présentation 2b).
    # À défaut, la réécriture de l'étape 2.
    dossier_pres = dossier_travail(slug) / "presentation"
    dossier_reec = dossier_travail(slug) / "reecriture"
    dossier_analyse = dossier_travail(slug) / "analyse_unites"
    _, corps_original = separer_frontmatter(original)
    detail = []
    for u in unites(corps_original):
        avant = "\n".join(u["lignes"])
        fichier_pres = dossier_pres / f"{u['id']}.md"
        fichier_reec = dossier_reec / f"{u['id']}.md"
        if fichier_pres.exists():
            apres = fichier_pres.read_text(encoding="utf-8")
        elif fichier_reec.exists():
            apres = fichier_reec.read_text(encoding="utf-8")
        else:
            apres = avant
        fichier_analyse = dossier_analyse / f"{u['id']}.json"
        problemes = (json.loads(fichier_analyse.read_text(encoding="utf-8")).get("problemes", [])
                     if fichier_analyse.exists() else [])
        detail.append({
            "id": u["id"],
            "titre": u["titre"],
            "modifiee": apres != avant,
            "problemes": [{"element": p.get("element", ""), "categorie": p.get("categorie", ""),
                           "explication": p.get("explication", ""), "correction": p.get("correction", "")}
                          for p in problemes],
            "avant": avant,
            "apres": apres,
        })
    # Nombre d'unités dont le texte a changé : comparaison unité par unité avec l'original.
    unites_reecrites = sum(1 for d in detail if d["modifiee"])

    date = datetime.now().strftime("%Y-%m-%d %H:%M")
    (dossier_contenu(slug) / "optimisation.json").write_text(json.dumps({
        "optimise": True,
        "date": date,
        "unites_reecrites": unites_reecrites,
        "unites": detail,
        "article_avant": original,
        "article_apres": actuel,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    # Vue lisible des changements : optimisation.md (avant/après par unité).
    ecrire_optimisation_md(slug, detail, unites_reecrites, date)

    if marquer_non_publie(slug):
        index = "Article publié = Non (ligne existante)"
    else:
        # Ligne absente de INDEX.md : elle est créée, « Article publié » = Non.
        ajouter_ligne_non_publiee(slug, actuel)
        index = "ligne créée dans INDEX.md (Article publié = Non)"
    trace_supprimee = retirer_publication(slug)
    statut("5", True,
           f"optimisation.json écrit ; index : {index} ; "
           f"trace de publication {'supprimée' if trace_supprimee else 'absente'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
