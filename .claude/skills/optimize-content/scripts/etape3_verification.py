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
"""Étape 3 de /optimize-content : assemblage de l'article candidat (sans appel claude, sans blocage).

Usage : etape3_verification.py <slug>
Assemble le frontmatter et les unités mises en forme (travail_optimisation/presentation/, issues de l'étape 2b)
dans article_candidat.md.
Les contrôles (blocs de code, images, sources, sections, mots inchangés) sont déjà faits unité par unité aux étapes 2
et 2b : un écart y renvoie le motif au modèle, qui corrige. Cette étape ne bloque jamais.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import sys

from commun import dossier_travail, lancer_etape, statut, texte_source
from sections import separer_frontmatter, unites


def main() -> int:
    if len(sys.argv) != 2:
        print("usage : etape3_verification.py <slug>", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    dossier = dossier_travail(slug)

    front, corps_orig = separer_frontmatter(texte_source(slug))
    if any(not (dossier / "presentation" / f"{u['id']}.md").exists() for u in unites(corps_orig)):
        lancer_etape("etape2b_presentation.py", slug)  # mises en forme manquantes : étape 2b relancée automatiquement
    morceaux: list[str] = [(dossier / "presentation" / f"{u['id']}.md").read_text(encoding="utf-8")
                           for u in unites(corps_orig)]

    candidat = front + "\n".join(morceaux)
    (dossier / "article_candidat.md").write_text(candidat, encoding="utf-8")
    statut("3", True, "article candidat assemblé")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
