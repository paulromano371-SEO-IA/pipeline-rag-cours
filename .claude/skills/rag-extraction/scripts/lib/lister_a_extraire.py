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
"""Liste les pdf a extraire pour /rag-extraction (commande sans argument).

Usage:
    python lister_a_extraire.py

Pour chaque PDF de corpusdedepart/ dont le condense existe dans
corpuscondense/<slug>.pdf, affiche le pdf s'il n'a pas encore d'extraction
exploitable, c'est-a-dire si l'une de ces conditions est vraie :
    - rag_data/work/<document_id>/pivot.md est absent
    - rag_data/work/<document_id>/status.json est absent
    - extraction.status de status.json n'est pas "done"
    - extraction.metadata.verdict de status.json n'est pas "ok" (ou absent)

Ne lance aucune extraction : lecture seule.
"""
from __future__ import annotations
# Garde-fou : force l'interpreteur du projet (.venv-rag), voir _rag_lib/venv_guard.py
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(next(p for p in _Path(__file__).resolve().parents if (p / ".claude" / "skills" / "_rag_lib").is_dir()) / ".claude" / "skills" / "_rag_lib"))
import venv_guard  # noqa: F401

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_rag_lib"))  # paths/status (partages entre etapes)

import paths
import status as status_lib


def _raison_a_extraire(work_dir: Path) -> str | None:
    """Motif pour lequel le pdf doit etre extrait, ou None s'il est a jour."""
    if not (work_dir / "pivot.md").exists():
        return "pivot.md absent"
    if not (work_dir / "status.json").exists():
        return "status.json absent"
    if not status_lib.is_done(work_dir, "extraction"):
        return "status non done"
    verdict = status_lib.load_status(work_dir).get("extraction", {}).get("metadata", {}).get("verdict")
    if verdict != "ok":
        return f"verdict {verdict!r}"
    return None


def afficher_criteres() -> None:
    # Les criteres affiches ici reflètent main() et _raison_a_extraire() :
    # si l'un d'eux change, cette liste doit etre mise a jour.
    print("**Critères de sélection** (un contenu doit remplir les trois) :")
    print("- le PDF est dans `corpusdedepart/` ;")
    print("- son condensé `corpuscondense/<slug>.pdf` existe ;")
    print("- il n'a pas d'extraction exploitable : `rag_data/work/<document_id>/pivot.md` absent, "
          "ou `status.json` absent, ou `extraction.status` différent de `done`, "
          "ou `extraction.metadata.verdict` différent de `ok`.")
    # Rappel des effets de la fin de la commande (etapes 1 a 3) : a tenir a jour avec ces etapes.
    print("\n**Après extraction d'un pdf** :")
    print("- `rag_data/work/<document_id>/pivot.md` est écrit (images dans `images/`) ;")
    print("- `meta.json` et `status.json` sont créés : le pdf sort de cette liste ;")
    print("- `/rag-nottext` peut ensuite démarrer sur ce pdf.\n")


def main() -> int:
    # Console Windows en cp1252 par defaut : les accents des noms de fichiers sortiraient en "�".
    sys.stdout.reconfigure(encoding="utf-8")
    afficher_criteres()
    if not paths.CORPUS_SOURCE_DIR.is_dir():
        print(f"ERREUR: dossier introuvable: {paths.CORPUS_SOURCE_DIR}", file=sys.stderr)
        return 1

    a_extraire = []
    for source_pdf in sorted(paths.CORPUS_SOURCE_DIR.glob("*.pdf")):
        condense_pdf = paths.CORPUS_CONDENSE_DIR / f"{paths._slugify_livre(source_pdf.stem)}.pdf"
        if not condense_pdf.is_file():
            continue
        document_id = paths.document_id_from_pdf(condense_pdf)
        raison = _raison_a_extraire(paths.work_dir_for(document_id))
        if raison is not None:
            a_extraire.append((source_pdf.name, document_id, raison))

    if not a_extraire:
        print("Aucun pdf a extraire.")
        return 0

    print(f"Pdfs a extraire : {len(a_extraire)}")
    for numero, (nom, document_id, raison) in enumerate(a_extraire, start=1):
        print(f"{numero}. {nom}")
        print(f"   document_id: {document_id}  |  {raison}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
