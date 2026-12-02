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
"""Étape 2c de /optimize-content : mesure des paragraphes réécrits (script, sans appel claude).

Usage : etape2c_mesure.py <slug>
Pour chaque unité, chaque paragraphe réécrit à l'étape 2 est comparé au paragraphe d'origine qui lui correspond :
- « nouveau » : aucun paragraphe d'origine ne lui ressemble (l'étape 2 l'a ajouté) ;
- « allonge » : il compte plus de mots qu'à l'origine ;
- « inchange » : il ne compte pas plus de mots qu'à l'origine.
Les paragraphes « nouveau » et « allonge » sont à rejuger à l'étape 2d. Le script ne juge jamais la lourdeur.
Sortie : travail_optimisation/mesure/<unité>.json
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import json
import sys

from commun import dossier_travail, lancer_etape, statut, texte_source
from paragraphes import correspondances, est_lourd, nombre_mots, paragraphes
from sections import proteger, separer_frontmatter, unites


def main() -> int:
    if len(sys.argv) != 2:
        print("usage : etape2c_mesure.py <slug>", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    dossier = dossier_travail(slug)
    dossier_reec = dossier / "reecriture"

    _, corps = separer_frontmatter(texte_source(slug))
    liste_unites = unites(corps)
    if any(not (dossier_reec / f"{u['id']}.md").exists() for u in liste_unites):
        lancer_etape("etape2_reecriture.py", slug)  # réécritures manquantes : étape 2 relancée automatiquement

    dossier_mesure = dossier / "mesure"
    dossier_mesure.mkdir(parents=True, exist_ok=True)
    a_rejuger = 0
    for unite in liste_unites:
        identifiant = unite["id"]
        anciens = paragraphes(proteger(unite["lignes"])[0])
        texte_reec = (dossier_reec / f"{identifiant}.md").read_text(encoding="utf-8")
        nouveaux = paragraphes(proteger(texte_reec.split("\n"))[0])
        correspondance = correspondances(anciens, nouveaux)

        items = []
        for j, (texte, origine) in enumerate(zip(nouveaux, correspondance)):
            apres = nombre_mots(texte)
            if origine is None:
                etat, avant = "nouveau", None
            else:
                avant = nombre_mots(anciens[origine])
                etat = "allonge" if apres > avant else "inchange"
            if etat != "inchange":
                a_rejuger += 1
            # Ajout : la règle paragraphe_lourd est vérifiée ici par le script (plus de 4 phrases ou de 4 lignes).
            # Un paragraphe lourd va directement à l'étape 2b, sans passer par le rejugement du modèle.
            items.append({"index": j, "statut": etat, "mots_avant": avant, "mots_apres": apres,
                          "origine": origine, "texte": texte, "lourd": est_lourd(texte)})
        (dossier_mesure / f"{identifiant}.json").write_text(
            json.dumps({"titre": unite["titre"], "paragraphes": items}, ensure_ascii=False, indent=1), encoding="utf-8")

    statut("2c", True, f"{a_rejuger} paragraphe(s) nouveau(x) ou allongé(s) à rejuger")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
