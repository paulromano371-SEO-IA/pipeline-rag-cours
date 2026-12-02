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
"""Étape 1 de /optimize-content : découverte de nouvelles catégories, puis analyse de chaque unité.

Usage : etape1_analyse.py <slug> [--force]
1. Découverte (un appel claude, sur l'article entier) : le modèle cherche des problèmes qui n'entrent dans
   aucune catégorie connue. Les nouvelles catégories sont ajoutées à scripts/categories.json.
2. Analyse (un appel claude par unité) : préambule, puis une unité par H2. Chaque problème reçoit une catégorie
   de la liste à jour, et une correction suggérée.
Sortie : travail_optimisation/decouverte.json et analyse.json.
Aucun seuil d'essais : tant qu'une réponse n'est pas valide, le motif est renvoyé au modèle.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import json
import re
import sys

from commun import (ajouter_categories, ajouter_termes, appel, dossier_travail, load_prompt, noms_categories,
                    pop_force, sauvegarder_article, statut, texte_categories, texte_source, texte_termes)
from sections import separer_frontmatter, unites

NOM_CATEGORIE = re.compile(r"^[a-z][a-z_]*$")


def parse_decouverte(raw: str) -> list[dict]:
    m = re.search(r"<decouverte>\s*(.*?)\s*</decouverte>", raw, re.S)
    if not m:
        raise ValueError("balise <decouverte> absente : réponds uniquement avec le bloc <decouverte>")
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON invalide : {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("nouvelles_categories"), list) \
            or not isinstance(data.get("nouveaux_termes"), list):
        raise ValueError("clés « nouvelles_categories » et « nouveaux_termes » (listes) requises")
    categories = []
    for c in data["nouvelles_categories"]:
        if not isinstance(c, dict) or not isinstance(c.get("nom"), str) or not isinstance(c.get("definition"), str):
            raise ValueError("chaque catégorie doit avoir un « nom » et une « definition » (chaînes)")
        if not NOM_CATEGORIE.match(c["nom"]):
            raise ValueError(f"nom « {c['nom']} » invalide : minuscules, sans accent, underscores seulement")
        categories.append({"nom": c["nom"], "definition": c["definition"].strip()})
    termes = []
    for t in data["nouveaux_termes"]:
        if not isinstance(t, dict) or not isinstance(t.get("terme"), str) or not t["terme"].strip() \
                or not isinstance(t.get("definition"), str) or t.get("type") not in ("anglicisme", "acronyme"):
            raise ValueError("chaque terme doit avoir « terme », « definition » (chaînes) et « type » (anglicisme ou acronyme)")
        termes.append({"terme": t["terme"].strip(), "type": t["type"], "definition": t["definition"].strip()})
    return {"categories": categories, "termes": termes}


def parse_analyse(raw: str) -> list[dict]:
    m = re.search(r"<analyse>\s*(.*?)\s*</analyse>", raw, re.S)
    if not m:
        raise ValueError("balise <analyse> absente : réponds uniquement avec le bloc <analyse>")
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON invalide : {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("problemes"), list):
        raise ValueError("clé « problemes » (liste) absente")
    connues = set(noms_categories())
    for p in data["problemes"]:
        if not isinstance(p, dict) or any(not isinstance(p.get(c), str) or not p[c].strip()
                                          for c in ("element", "categorie", "explication", "correction")):
            raise ValueError("un problème doit avoir les 4 champs texte : element, categorie, explication, correction")
        if p["categorie"] not in connues:
            raise ValueError(f"catégorie « {p['categorie']} » inconnue : utilise une catégorie de la liste")
    return data["problemes"]


def main() -> int:
    force = pop_force()
    if len(sys.argv) != 2:
        print("usage : etape1_analyse.py <slug> [--force]", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    sauvegarder_article(slug)

    dossier = dossier_travail(slug)
    dossier.mkdir(parents=True, exist_ok=True)
    texte = texte_source(slug)
    _, corps = separer_frontmatter(texte)

    # 1. Découverte de nouvelles catégories (une fois par article, sauf --force)
    decouverte_path = dossier / "decouverte.json"
    if decouverte_path.exists() and not force:
        print("  [découverte] déjà faite (decouverte.json présent, --force pour la refaire)")
    else:
        system_decouverte = (load_prompt("etape1_decouverte.md")
                             .replace("{{CATEGORIES}}", texte_categories())
                             .replace("{{TERMES}}", texte_termes())
                             + "\n\n# Article complet\n\n" + texte)
        nouvelles = appel(slug, "1", system_decouverte,
                          "Recherche de nouvelles catégories et de nouveaux termes sur cet article.", parse_decouverte)
        ajoutees = ajouter_categories(nouvelles["categories"])
        ajoutes_termes = ajouter_termes(nouvelles["termes"])
        decouverte_path.write_text(json.dumps({"ajoutees_categories": ajoutees, "ajoutes_termes": ajoutes_termes},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  [découverte] catégories ajoutées : {', '.join(ajoutees) or 'aucune'}")
        print(f"  [découverte] termes conservés ajoutés : {', '.join(ajoutes_termes) or 'aucun'}")

    # 2. Analyse de chaque unité, avec la liste de catégories à jour
    sortie = dossier / "analyse.json"
    if sortie.exists() and not force:
        print("[étape 1] DÉJÀ FAIT — analyse.json présent (relancer avec --force pour la refaire)")
        return 0
    system = (load_prompt("etape1.md")
              .replace("{{CATEGORIES}}", texte_categories())
              .replace("{{TERMES}}", texte_termes())
              + "\n\n# Article complet (contexte)\n\n" + texte)

    # Chaque unité est enregistrée dès qu'elle est analysée : une interruption ne fait rien perdre.
    dossier_unites = dossier / "analyse_unites"
    dossier_unites.mkdir(parents=True, exist_ok=True)
    resultats: dict[str, dict] = {}
    for unite in unites(corps):
        contenu = "\n".join(unite["lignes"])
        if not contenu.strip():
            continue
        fichier = dossier_unites / f"{unite['id']}.json"
        if fichier.exists() and not force:
            resultats[unite["id"]] = json.loads(fichier.read_text(encoding="utf-8"))
            print(f"  [analyse] {unite['id']} : déjà analysée")
            continue
        libelle = f"section H2 « {unite['titre']} »" if unite["titre"] else "préambule (H1, introduction, essentiel, sommaire)"
        problemes = appel(slug, "1", system, f"Unité à analyser : {libelle}\n\n{contenu}", parse_analyse)
        resultat = {"titre": unite["titre"], "problemes": problemes}
        fichier.write_text(json.dumps(resultat, ensure_ascii=False, indent=1), encoding="utf-8")
        resultats[unite["id"]] = resultat
        print(f"  [analyse] {unite['id']} : {len(problemes)} problème(s)")

    sortie.write_text(json.dumps(resultats, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(len(v["problemes"]) for v in resultats.values())
    statut("1", True, f"{len(resultats)} unité(s) analysée(s), {total} problème(s) relevé(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
