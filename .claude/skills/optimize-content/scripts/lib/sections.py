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
"""Découpage d'un article en unités (préambule, puis une par H2), et protection des blocs de code et des images.

Une unité = les lignes entre deux titres H2. Le préambule = tout ce qui précède le premier H2
(titre H1, introduction, bloc essentiel, sommaire s'il existe).
Les blocs de code et les lignes d'image ne sont jamais réécrits : ils sont remplacés par un jeton
([[BLOC_n]] ou [[IMG_n]]) pendant la réécriture, puis remis à l'identique.
"""
from __future__ import annotations

import re

FRONT = re.compile(r"^---\n.*?\n---\n", re.S)
SRC = re.compile(r"<!--src:[^>]*-->")
IMAGE = re.compile(r"^!\[[^\]]*\]\([^)]*\)\s*$")
JETON = re.compile(r"\[\[(?:BLOC|IMG)_\d+\]\]")


def separer_frontmatter(texte: str) -> tuple[str, str]:
    """(frontmatter, corps). Le frontmatter garde son saut de ligne final : frontmatter + corps = texte."""
    m = FRONT.match(texte)
    if m:
        return m.group(0), texte[m.end():]
    return "", texte


def trouver_blocs(lignes: list[str]) -> list[tuple[int, int]]:
    """(indice de la ligne ```langage, indice de la ligne ```) pour chaque bloc de code."""
    blocs, debut = [], None
    for i, ligne in enumerate(lignes):
        if debut is None:
            if ligne.startswith("```"):
                debut = i
        elif ligne.strip() == "```":
            blocs.append((debut, i))
            debut = None
    return blocs


def unites(corps: str) -> list[dict]:
    """Un dict par unité : {id, titre, lignes}. Un « ## » situé dans un bloc de code n'est pas un titre."""
    lignes = corps.split("\n")
    dans_bloc: set[int] = set()
    for d, f in trouver_blocs(lignes):
        dans_bloc.update(range(d, f + 1))
    coupures = [i for i, l in enumerate(lignes) if i not in dans_bloc and l.startswith("## ")]
    debuts = sorted(set([0] + coupures))
    fins = debuts[1:] + [len(lignes)]
    resultat = []
    for d, f in zip(debuts, fins):
        morceau = lignes[d:f]
        titre = morceau[0][3:].strip() if morceau and morceau[0].startswith("## ") else ""
        if titre:
            identifiant = f"section_{len(resultat)}"
        else:
            identifiant = "preambule"
        resultat.append({"id": identifiant, "titre": titre, "lignes": morceau})
    return resultat


def proteger(lignes: list[str]) -> tuple[str, dict[str, list[str]]]:
    """Remplace chaque bloc de code par [[BLOC_n]] et chaque ligne d'image par [[IMG_n]].
    Renvoie le texte protégé et le contenu original de chaque jeton."""
    par_debut = dict(trouver_blocs(lignes))
    originaux: dict[str, list[str]] = {}
    sortie: list[str] = []
    nb = ni = 0
    i = 0
    while i < len(lignes):
        if i in par_debut:
            f = par_debut[i]
            nb += 1
            jeton = f"[[BLOC_{nb}]]"
            originaux[jeton] = lignes[i:f + 1]
            sortie.append(jeton)
            i = f + 1
            continue
        if IMAGE.match(lignes[i]):
            ni += 1
            jeton = f"[[IMG_{ni}]]"
            originaux[jeton] = [lignes[i]]
            sortie.append(jeton)
        else:
            sortie.append(lignes[i])
        i += 1
    return "\n".join(sortie), originaux


def restaurer(texte: str, originaux: dict[str, list[str]]) -> str:
    """Remet le contenu original à la place de chaque jeton (jeton seul sur sa ligne)."""
    sortie: list[str] = []
    for ligne in texte.split("\n"):
        s = ligne.strip()
        if s in originaux:
            sortie.extend(originaux[s])
        else:
            sortie.append(ligne)
    return "\n".join(sortie)
