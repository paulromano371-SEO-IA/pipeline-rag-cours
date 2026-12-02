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
"""Paragraphes et mesures pour la phase de présentation (étapes 2b, 2c, 2d). Aucun appel claude.

Un paragraphe = un bloc séparé par une ligne vide, hors titres et hors blocs qui ne contiennent que des jetons.
Un paragraphe réécrit est associé au paragraphe d'origine qui lui ressemble le plus.
"""
from __future__ import annotations

import math
import re
from difflib import SequenceMatcher

from commun import charger_categories
from sections import JETON

# Catégories de présentation : celles marquées « type": "presentation" » dans categories.json (seule source).
PRESENTATION = {c["nom"] for c in charger_categories() if c.get("type") == "presentation"}


def texte_categories_presentation() -> str:
    """Définitions des catégories de présentation, telles qu'elles sont injectées dans le prompt de rejugement."""
    return "\n".join(f"- `{c['nom']}` : {c['definition']}"
                     for c in charger_categories() if c.get("type") == "presentation")

SEUIL_ASSOCIATION = 0.4  # ressemblance minimale pour dire qu'un paragraphe réécrit vient d'un paragraphe d'origine
SEUIL_PHRASES_LOURD = 4  # règle paragraphe_lourd : plus de 4 phrases...
SEUIL_LIGNES_LOURD = 4   # ...ou plus de 4 lignes à l'écran
CARACTERES_PAR_LIGNE = 90  # largeur approximative d'une ligne à l'écran (estimation, la fenêtre n'est pas connue)


def est_lourd(texte: str) -> bool:
    """Règle paragraphe_lourd, calculée par le script (et non par le modèle) : plus de 4 phrases ou plus de 4 lignes.
    Les listes et tableaux déjà mis en forme ne sont pas concernés."""
    if re.match(r"\s*([-*+]|\d+\.|\|)\s", texte):
        return False
    propre = re.sub(r"<!--.*?-->", "", texte).strip()  # les commentaires <!--src:...--> ne se lisent pas
    phrases = [p for p in re.split(r"(?<=[.!?])\s+", propre) if p.strip()]
    lignes = math.ceil(len(propre) / CARACTERES_PAR_LIGNE)
    return len(phrases) > SEUIL_PHRASES_LOURD or lignes > SEUIL_LIGNES_LOURD
MARQUES = re.compile(r"[*_#>`|\-•]")  # balisage Markdown, ignoré quand on compare les mots
TITRE_AJOUTE = re.compile(r"^\s*(\*\*[^*\n]+\*\*|### .+)\s*$")  # petit titre que la phase de présentation peut ajouter


def mots(texte: str) -> list[str]:
    """Mots du texte, sans balisage Markdown. Sert à vérifier que la mise en forme n'a pas changé les mots."""
    return MARQUES.sub(" ", texte).split()


def mots_utiles(texte: str) -> list[str]:
    """Mots du texte, jetons exclus : c'est la longueur réelle du paragraphe."""
    return mots(JETON.sub(" ", texte))


def norme(texte: str) -> str:
    return " ".join(mots_utiles(texte)).lower()


def nombre_mots(texte: str) -> int:
    return len(mots_utiles(texte))


def paragraphes(texte_protege: str) -> list[str]:
    """Liste des paragraphes d'une unité protégée (jetons à la place des blocs de code et des images)."""
    garder = []
    for bloc in re.split(r"\n\s*\n", texte_protege):
        lignes = [l for l in bloc.split("\n") if not l.lstrip().startswith("#")]
        texte = "\n".join(lignes).strip()
        if texte and mots_utiles(texte):
            garder.append(texte)
    return garder


def correspondances(anciens: list[str], nouveaux: list[str]) -> list[int | None]:
    """Pour chaque paragraphe réécrit : indice du paragraphe d'origine le plus proche, ou None si aucun ne lui ressemble."""
    resultat = []
    for n in nouveaux:
        meilleur, score = None, 0.0
        for i, a in enumerate(anciens):
            # comparaison mot à mot (et non caractère à caractère) : rapide, et suffisante pour une association
            r = SequenceMatcher(None, norme(a).split(), norme(n).split(), autojunk=False).ratio()
            if r > score:
                meilleur, score = i, r
        resultat.append(meilleur if score >= SEUIL_ASSOCIATION else None)
    return resultat


def paragraphes_tagues(anciens: list[str], problemes: list[dict]) -> tuple[dict[int, list[dict]], list[str]]:
    """{indice de paragraphe d'origine : problèmes de présentation de l'étape 1}, et extraits non retrouvés."""
    tagues: dict[int, list[dict]] = {}
    non_trouves: list[str] = []
    for p in problemes:
        if p.get("categorie") not in PRESENTATION:
            continue
        extrait = norme(p.get("element", ""))
        trouve = False
        for i, a in enumerate(anciens):
            if extrait and extrait in norme(a):
                tagues.setdefault(i, []).append(p)
                trouve = True
        if not trouve:
            non_trouves.append(p.get("element", ""))
    return tagues, non_trouves
