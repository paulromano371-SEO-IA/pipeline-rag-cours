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
"""Mode --liste de /create-content : lit une liste d'expressions dans expressions/.

Usage :
  liste_expressions.py <fichier.txt>
Le fichier est un nom seul, situé dans <racine>/expressions/. Une expression par ligne ; les
lignes vides sont ignorées, les doublons retirés. Affiche la liste numérotée, avec une marque
pour les expressions dont le slug existe déjà dans rag_data/content/work/ (elles seront reprises
par les étapes, pas recréées). Lecture seule.
Codes de sortie : 0 OK, 2 usage, fichier absent ou sans expression.
"""
from __future__ import annotations

import sys
from pathlib import Path

from slugs import slugify_expression

RACINE = next(p for p in Path(__file__).resolve().parents if (p / ".claude").is_dir())
EXPRESSIONS_DIR = RACINE / "expressions"
CONTENT_WORK = RACINE / "rag_data" / "content" / "work"


def lire_expressions(fichier: Path) -> list[str]:
    """Expressions non vides et uniques, dans l'ordre du fichier."""
    expressions: list[str] = []
    # utf-8-sig : tolère le BOM qu'écrivent certains éditeurs Windows.
    for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
        texte = ligne.strip()
        if texte and texte not in expressions:
            expressions.append(texte)
    return expressions


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows : sans cela, les accents sortent en cp1252
    if len(sys.argv) != 2:
        print("usage : liste_expressions.py <fichier.txt>", file=sys.stderr)
        return 2
    nom = sys.argv[1].strip()
    fichier = EXPRESSIONS_DIR / nom
    if Path(nom).name != nom or not fichier.is_file():
        print(f"fichier introuvable dans expressions/ : {nom}", file=sys.stderr)
        return 2
    expressions = lire_expressions(fichier)
    if not expressions:
        print(f"aucune expression dans expressions/{nom}", file=sys.stderr)
        return 2

    print(f"## Liste : {nom} — {len(expressions)} expression(s) à traiter\n")
    for numero, expression in enumerate(expressions, 1):
        slug = slugify_expression(expression)
        deja = f" (déjà présent : {slug})" if (CONTENT_WORK / slug).is_dir() else ""
        print(f"{numero}. {expression}{deja}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
