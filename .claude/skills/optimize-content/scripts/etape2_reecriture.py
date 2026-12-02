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
"""Étape 2 de /optimize-content : réécriture unité par unité (appel claude : une par unité qui a des problèmes).

Usage : etape2_reecriture.py <slug> [--force]
Pour chaque unité (préambule ou section H2) :
- sans problème relevé à l'étape 1 : l'unité est reprise telle quelle, sans appel claude ;
- avec problèmes : claude réécrit le texte de l'unité. Les blocs de code et les images sont protégés par des jetons
  et remis à l'identique ; les commentaires <!--src:...--> doivent être conservés à l'identique.
Sortie : travail_optimisation/reecriture/<unité>.md (texte complet de l'unité, saut de ligne compris).
Une unité déjà réécrite est réutilisée (relancer avec --force pour la refaire).
Codes de sortie : 0 OK, 2 échec.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import json
import re
import sys

from commun import (appel, dossier_travail, lancer_etape, load_prompt, pop_force, sauvegarder_article, statut,
                    texte_source, texte_termes)
from sections import JETON, SRC, proteger, restaurer, separer_frontmatter, unites

# Mentions interdites dans le texte réécrit (sources, et allusions à une version précédente).
INTERDIT = re.compile(r"\b(livres?|pdf|ouvrages?)\b", re.I)
ALLUSION = re.compile(r"version (précédente|initiale|d'origine)|article (corrigé|réécrit|modifié)", re.I)


def verifier(texte: str, originaux: dict[str, list[str]], est_section: bool, src_orig: set[str]) -> None:
    """Contrôles déterministes sur le texte protégé (jetons encore présents). Lève ValueError au premier écart."""
    if not texte.strip():
        raise ValueError("unité vide : réécris le texte de l'unité")
    attendus = sorted(originaux)
    trouves = sorted(JETON.findall(texte))
    if trouves != attendus:
        raise ValueError(f"chaque jeton doit apparaître exactement une fois, sans rien ajouter ni supprimer : "
                         f"attendus {attendus}, trouvés {trouves}")
    # Ne contrôle que les vrais jetons ([[BLOC_n]] / [[IMG_n]]) : un « [[ » ordinaire (notation matricielle) est du texte.
    for ligne in texte.split("\n"):
        if JETON.search(ligne) and ligne.strip() not in originaux:
            raise ValueError("un jeton doit être seul sur sa ligne, sans autre texte")
    if "```" in texte:
        raise ValueError("n'écris aucun bloc de code : les blocs sont déjà protégés par leurs jetons")
    titres = [l for l in texte.split("\n") if l.startswith("## ")]
    if est_section:
        if len(titres) != 1 or not texte.startswith("## "):
            raise ValueError("la section doit commencer par un seul titre H2 (« ## »), en première ligne")
    elif titres:
        raise ValueError("le préambule ne doit contenir aucun titre H2")
    src_new = set(SRC.findall(texte))
    if src_new != src_orig:
        raise ValueError(f"les commentaires <!--src:...--> doivent être conservés à l'identique : "
                         f"manquants {sorted(src_orig - src_new)}, ajoutés {sorted(src_new - src_orig)}")
    if INTERDIT.search(texte):
        raise ValueError(f"mention interdite « {INTERDIT.search(texte).group(0)} » : ne cite jamais le livre, le pdf ou un ouvrage")
    if ALLUSION.search(texte):
        raise ValueError("ne fais jamais allusion à une version précédente ou à une modification de l'article")


def main() -> int:
    force = pop_force()
    if len(sys.argv) != 2:
        print("usage : etape2_reecriture.py <slug> [--force]", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    sauvegarder_article(slug)

    dossier = dossier_travail(slug)
    analyse_path = dossier / "analyse.json"
    if not analyse_path.exists():
        lancer_etape("etape1_analyse.py", slug)  # l'étape manquante est faite automatiquement
    analyse = json.loads(analyse_path.read_text(encoding="utf-8"))

    texte = texte_source(slug)
    _, corps = separer_frontmatter(texte)
    dossier_reec = dossier / "reecriture"
    dossier_reec.mkdir(parents=True, exist_ok=True)
    system = (load_prompt("etape2.md").replace("{{TERMES}}", texte_termes())
              + "\n\n# Article complet (contexte)\n\n" + texte)

    reecrites = 0
    for unite in unites(corps):
        identifiant = unite["id"]
        contenu = "\n".join(unite["lignes"])
        fichier = dossier_reec / f"{identifiant}.md"
        if fichier.exists() and not force:
            print(f"  [réécriture] {identifiant} : réutilisée (--force pour la refaire)")
            continue
        problemes = analyse.get(identifiant, {}).get("problemes", [])
        if not contenu.strip() or not problemes:
            fichier.write_text(contenu, encoding="utf-8")
            print(f"  [réécriture] {identifiant} : aucun problème, reprise telle quelle")
            continue

        # Espaces de début et de fin conservés tels quels, pour garder l'espacement entre les sections.
        prefixe = contenu[: len(contenu) - len(contenu.lstrip("\n"))]
        suffixe = contenu[len(contenu.rstrip("\n")):]
        protege, originaux = proteger(unite["lignes"])
        texte_protege = protege.strip("\n")
        est_section = bool(unite["titre"])
        src_orig = set(SRC.findall(protege))

        def parse(raw: str, originaux=originaux, est_section=est_section,
                  src_orig=src_orig, prefixe=prefixe, suffixe=suffixe) -> str:
            m = re.search(r"<unite>\n?(.*?)\n?</unite>", raw, re.S)
            if not m:
                raise ValueError("balise <unite> absente : réponds uniquement avec le bloc <unite>")
            sortie = m.group(1).strip("\n")
            verifier(sortie, originaux, est_section, src_orig)
            return prefixe + restaurer(sortie, originaux) + suffixe

        liste_problemes = "\n".join(
            f"- « {p['element']} » ({p['categorie']}) : {p['explication']} "
            f"→ correction suggérée : {p['correction']}"
            for p in problemes)
        libelle = (f"section H2 « {unite['titre']} »" if est_section
                   else "préambule (H1, introduction, bloc essentiel, sommaire)")
        user = (f"Unité à réécrire : {libelle}\n\n"
                f"Problèmes relevés à l'étape 1 à corriger :\n{liste_problemes}\n\n"
                f"Texte de l'unité (les jetons [[BLOC_n]] et [[IMG_n]] restent à l'identique, "
                f"ils peuvent seulement changer de place au sein de l'unité) :\n\n{texte_protege}")
        nouveau = appel(slug, "2", system, user, parse)
        fichier.write_text(nouveau, encoding="utf-8")
        reecrites += 1
        print(f"  [réécriture] {identifiant} : {len(problemes)} problème(s) traité(s)")

    statut("2", True, f"{reecrites} unité(s) réécrite(s) par claude, les autres reprises telles quelles")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
