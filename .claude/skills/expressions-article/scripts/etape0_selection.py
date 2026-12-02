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
"""Étape 0 de /expressions-article : liste des articles à analyser, ou résolution d'un numéro en slug.

Usage : etape0_selection.py [<slug>|<numéro>] [--refaire]
Sans argument : critères de sélection + liste numérotée, aucune modification.
Avec <numéro> ou <slug> : affiche le slug retenu (le numéro est celui de la liste).
--refaire : la liste porte sur TOUS les articles publiés, y compris ceux qui ont déjà un rapport.
Aucun appel claude, aucune écriture.
Codes de sortie : 0 OK (y compris liste vide), 2 échec.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(next(p for p in _Path(__file__).resolve().parents if (p / ".claude" / "skills" / "_rag_lib").is_dir()) / ".claude" / "skills" / "_rag_lib"))
import venv_guard  # noqa: F401
_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import sys

from inc_articles import is_published, list_slugs
from inc_extraction import dossier_expression

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def has_report(slug: str) -> bool:
    return (dossier_expression(slug) / "expressions.md").is_file()


def list_pending(refaire: bool = False) -> list[str]:
    # Articles publiés sans rapport d'expressions ; avec refaire, tous les articles publiés (réanalyse).
    # Cette liste sert aussi à résoudre un numéro en slug : les deux restent donc cohérents.
    return [slug for slug in list_slugs()
            if is_published(slug) and (refaire or not has_report(slug))]


def message_rien_a_traiter() -> str:
    publies = [slug for slug in list_slugs() if is_published(slug)]
    avec_rapport = [slug for slug in publies if has_report(slug)]
    return (f"Tous les articles publiés possèdent un rapport d'expression "
            f"({len(publies)} publiés, {len(avec_rapport)} avec rapport).")


def lister(refaire: bool) -> None:
    # Les critères sont toujours affichés (même liste vide) ; ils reflètent list_pending() :
    # si elle change, ce texte doit suivre.
    slugs = list_pending(refaire)
    if refaire:
        print("Critère de sélection (--refaire) : l'article est publié (rapport existant ou non).")
    else:
        print("Critères de sélection (un article doit remplir les deux) :")
        print("- il est dans `rag_data/content/work/` et publié ;")
        print("- il n'a pas encore de rapport (pas d'`expressions.md` dans `rag_data/expressions/work/<slug>/`).")
    # Rappel des effets de l'analyse (expressions_article.py) : à tenir à jour avec ce script.
    print("\nAprès analyse d'un article :")
    print("- `expressions.md` et `expressions.json` sont écrits dans `rag_data/expressions/work/<slug>/` ;")
    if refaire:
        print("- le rapport précédent est remplacé et le cache des appels LLM est ignoré ;")
    else:
        print("- l'article sort de cette liste (il a désormais un rapport) ;")
    print("- une ligne est ajoutée ou remplacée dans `rag_data/expressions/INDEX.md` ;")
    print("- les nouveaux sujets à rédiger sont ajoutés dans `rag_data/expressions/EXPRESSIONS.md` ;")
    print("- l'article lui-même n'est jamais modifié.")
    print()
    if not slugs:
        print(message_rien_a_traiter())
        if not refaire:
            print("\nPour réanalyser les articles publiés : `/expressions-article --refaire`")
        return
    print("Articles à réanalyser (« rapport existant » = déjà analysé) :\n" if refaire else "Articles à analyser :\n")
    for n, slug in enumerate(slugs, start=1):
        marque = " — rapport existant" if refaire and has_report(slug) else ""
        print(f"{n:>3}. `{slug}`{marque}")
    print(f"\n{len(slugs)} article(s)")


def main() -> int:
    args = sys.argv[1:]
    refaire = "--refaire" in args
    args = [a for a in args if a != "--refaire"]
    if not args:
        lister(refaire)
        return 0
    if len(args) != 1:
        print("usage : etape0_selection.py [<slug>|<numéro>] [--refaire]", file=sys.stderr)
        return 2
    cible = args[0].strip()
    if cible.isdigit():
        slugs = list_pending(refaire)
        numero = int(cible)
        if not 1 <= numero <= len(slugs):
            print(f"ÉCHEC étape 0 : numéro {numero} hors liste (1 à {len(slugs)})", file=sys.stderr)
            return 2
        slug = slugs[numero - 1]
    else:
        slug = cible
        if slug not in list_slugs():  # un slug explicite reste accepté, même hors liste
            print(f"ÉCHEC étape 0 : aucun article `{slug}` dans rag_data/content/work/", file=sys.stderr)
            return 2
    print(f"OK étape 0 : article `{slug}` sélectionné")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
