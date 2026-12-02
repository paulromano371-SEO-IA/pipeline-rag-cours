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
"""Étape 0b de /optimize-content : sauvegarde de l'article avant toute modification (sans appel claude).

Usage : etape0b_sauvegarde.py <slug>
Effet : copie article.md dans sauvegarde_avant_optimisation/article.md.
Une sauvegarde existante n'est jamais écrasée.
Codes de sortie : 0 OK, 2 échec.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import sys

from commun import SAUVEGARDE, dossier_contenu, statut


def main() -> int:
    if len(sys.argv) != 2:
        print("usage : etape0b_sauvegarde.py <slug>", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    if not (dossier_contenu(slug) / "article.md").exists():
        statut("0b", False, f"article.md introuvable pour `{slug}`")
        return 2
    cible = dossier_contenu(slug) / SAUVEGARDE / "article.md"
    deja = cible.exists()
    if not deja:
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_bytes((dossier_contenu(slug) / "article.md").read_bytes())
    statut("0b", True, f"{'sauvegarde existante conservée' if deja else 'sauvegarde créée'} : {cible}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
