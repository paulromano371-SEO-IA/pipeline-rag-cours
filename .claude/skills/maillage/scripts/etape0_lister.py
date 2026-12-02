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
"""Étape 0 de /maillage : liste les articles PUBLIÉS sans rapport de maillage.

- Publié      : rag_data/content/published/<slug>.json
- Sans rapport : pas de rag_data/maillage/work/<slug>/<slug>.md.
- Numéro      : rang alphabétique parmi TOUS les dossiers de rag_data/content/work/ (et non dans la liste filtrée),
                pour que le numéro passé à etape3_links.py reste juste.

Usage:
    etape0_lister.py            liste numérotée (affichée par /maillage)
    etape0_lister.py --slugs    un slug par ligne (boucle « --all » de /maillage, traitée un par un)

Lecture seule. Codes de sortie : 0 ok.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun  # noqa: E402


def sans_rapport() -> tuple[list[tuple[int, str, str]], int, int]:
    """(liste de (numéro, slug, titre), nombre d'articles publiés, nombre de publiés avec rapport)."""
    lignes, publies, avec_rapport = [], 0, 0
    for numero, dossier in enumerate(commun.dossiers_articles(), 1):
        slug = dossier.name
        if not commun.publie(slug):
            continue
        publies += 1
        if commun.a_rapport(slug):
            avec_rapport += 1
            continue
        lignes.append((numero, slug, commun.titre_article(dossier)))
    return lignes, publies, avec_rapport


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slugs", action="store_true", help="un slug par ligne, sans mise en forme")
    args = ap.parse_args()

    lignes, publies, avec_rapport = sans_rapport()
    if args.slugs:
        for _, slug, _ in lignes:
            print(slug)
        return 0
    if not lignes:
        print(f"Aucun article publié n'est sans rapport de maillage ({avec_rapport} articles publiés sur {publies} ont un rapport de maillage).")
        return 0
    # Les critères reflètent la boucle de sans_rapport() (commun.publie, commun.a_rapport) :
    # si l'un d'eux change, ce texte doit être mis à jour.
    print("**Critères de sélection** (un contenu doit remplir les deux) :")
    print("- son article est publié (`rag_data/content/published/<slug>.json` existe) ;")
    print("- il n'a pas encore de rapport de maillage (`rag_data/maillage/work/<slug>/<slug>.md` absent).")
    # Rappel des effets de la fin de la commande (étape 3) : à tenir à jour avec cette étape.
    print("\n**Après maillage d'un article** :")
    print("- `rag_data/maillage/work/<slug>/<slug>.md` et `<slug>.json` sont créés : l'article sort de cette liste ;")
    print("- `rag_data/maillage/INDEX.md` est mis à jour ;")
    print("- l'article et WordPress ne sont pas modifiés : les liens sont appliqués par `/publish-maillage`.")
    print("\nArticles publiés sans rapport de maillage :")
    print()
    for n, (numero, slug, titre) in enumerate(lignes, 1):
        print(f"{n}. `{slug}` — {titre} (n° {numero})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
