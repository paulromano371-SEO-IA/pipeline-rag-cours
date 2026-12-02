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
"""Étape 2d de /optimize-content : rejugement des paragraphes allongés ou nouveaux (appel claude par unité).

Usage : etape2d_rejugement.py <slug> [--force]
Le modèle juge les paragraphes signalés à l'étape 2c, avec les catégories de présentation de categories.json. Il ne réécrit rien : il dit seulement lesquels ont un problème de présentation.
Ceux-là passeront par la phase de présentation (étape 2b).
Sortie : travail_optimisation/rejugement/<unité>.json
Une unité déjà jugée est réutilisée (relancer avec --force pour la refaire).
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import json
import re
import sys

from commun import appel, dossier_travail, lancer_etape, load_prompt, pop_force, statut, texte_source
from paragraphes import PRESENTATION, texte_categories_presentation


def parse_rejugement(raw: str, ids: set[str]) -> list[dict]:
    m = re.search(r"<rejugement>\s*(.*?)\s*</rejugement>", raw, re.S)
    if not m:
        raise ValueError("balise <rejugement> absente : réponds uniquement avec le bloc <rejugement>")
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON invalide : {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("paragraphes"), list):
        raise ValueError("clé « paragraphes » (liste) absente")
    resultat = []
    for p in data["paragraphes"]:
        if not isinstance(p, dict) or p.get("id") not in ids:
            raise ValueError(f"identifiant inconnu : utilise seulement {', '.join(sorted(ids))}")
        if p.get("categorie") not in PRESENTATION:
            raise ValueError(f"catégorie attendue : {', '.join(sorted(PRESENTATION))}")
        if not isinstance(p.get("explication"), str) or not p["explication"].strip():
            raise ValueError("« explication » (texte) requise")
        resultat.append({"index": int(p["id"][1:]) - 1, "categorie": p["categorie"],
                         "explication": p["explication"].strip()})
    return resultat


def main() -> int:
    force = pop_force()
    if len(sys.argv) != 2:
        print("usage : etape2d_rejugement.py <slug> [--force]", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    dossier = dossier_travail(slug)
    dossier_mesure = dossier / "mesure"
    if not dossier_mesure.is_dir() or not any(dossier_mesure.glob("*.json")):
        lancer_etape("etape2c_mesure.py", slug)  # mesure manquante : étape 2c relancée automatiquement

    dossier_rejugement = dossier / "rejugement"
    dossier_rejugement.mkdir(parents=True, exist_ok=True)
    system = (load_prompt("etape2d_rejugement.md")
              .replace("{{CATEGORIES_PRESENTATION}}", texte_categories_presentation())
              + "\n\n# Article complet (contexte)\n\n" + texte_source(slug))

    rejuges = 0
    for fichier in sorted(dossier_mesure.glob("*.json")):
        mesure = json.loads(fichier.read_text(encoding="utf-8"))
        sortie = dossier_rejugement / fichier.name
        if sortie.exists() and not force:
            print(f"  [rejugement] {fichier.stem} : déjà jugée (--force pour la refaire)")
            continue
        candidats = [p for p in mesure["paragraphes"] if p["statut"] != "inchange"]
        if not candidats:
            sortie.write_text(json.dumps({"paragraphes": []}, ensure_ascii=False, indent=1), encoding="utf-8")
            continue

        lignes = []
        for p in candidats:
            if p["statut"] == "nouveau":
                taille = f"paragraphe nouveau, {p['mots_apres']} mots"
            else:
                taille = f"allongé : {p['mots_avant']} → {p['mots_apres']} mots"
            lignes.append(f"[P{p['index'] + 1}] ({taille})\n{p['texte']}")
        ids = {f"P{p['index'] + 1}" for p in candidats}
        libelle = f"section H2 « {mesure['titre']} »" if mesure["titre"] else "préambule"
        user = f"Unité : {libelle}\n\nParagraphes à juger :\n\n" + "\n\n".join(lignes)
        resultat = appel(slug, "2d", system, user, lambda raw, ids=ids: parse_rejugement(raw, ids))
        sortie.write_text(json.dumps({"paragraphes": resultat}, ensure_ascii=False, indent=1), encoding="utf-8")
        rejuges += len(resultat)
        print(f"  [rejugement] {fichier.stem} : {len(resultat)} paragraphe(s) à mettre en forme")

    statut("2d", True, f"{rejuges} paragraphe(s) signalé(s) en présentation après rejugement")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
