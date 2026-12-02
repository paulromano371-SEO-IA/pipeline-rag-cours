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
"""Étape 4 de /optimize-content : écriture de article.md à partir de l'article candidat (étape 3).

Usage : etape4_ecriture.py <slug>
Effets, seulement si le contenu a réellement changé :
- sauvegarde de l'original (travail_optimisation/article_original.md) puis article.md remplacé.
L'index, optimisation.json et la trace de publication sont traités par l'étape 5.
Codes de sortie : 0 OK, 2 échec (candidat absent).
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import sys

from commun import dossier_contenu, dossier_travail, lancer_etape, statut, texte_source


def main() -> int:
    if len(sys.argv) != 2:
        print("usage : etape4_ecriture.py <slug>", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    travail = dossier_travail(slug)
    candidat_path = travail / "article_candidat.md"
    if not candidat_path.exists():
        lancer_etape("etape3_verification.py", slug)  # étape 3 relancée automatiquement si elle manque

    original = texte_source(slug)
    candidat = candidat_path.read_text(encoding="utf-8")
    if candidat == original:
        statut("4", True, "aucun changement : article.md laissé tel quel")
        return 0

    article_original = travail / "article_original.md"
    if not article_original.exists():
        article_original.write_text(original, encoding="utf-8")
    (dossier_contenu(slug) / "article.md").write_text(candidat, encoding="utf-8")
    statut("4", True, "article.md mis à jour")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
