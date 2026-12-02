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
"""Lance UN lot de /rag-concepts et termine TOUJOURS par une ligne de bilan.

Usage :
    python .claude/skills/rag-concepts/scripts/concepts_lot.py <document_id | pdf | dossier> [--batch-size 40] [--reset]

`--reset` (a n'utiliser que sur le tout premier lot) est transmis tel quel a
/rag-concepts. Sans lui, la commande reprend le lot suivant.

Ce script n'enchaine volontairement PAS plusieurs lots : un lot dure de
quelques dizaines de secondes a quelques minutes, et une commande de plus de
10 minutes est passee en arriere-plan par l'application (ce que le pipeline
interdit). Un lot par appel ; la derniere ligne de sortie dit quoi faire.

Sortie : la sortie brute complete de /rag-concepts (stdout et stderr
fusionnes, en UTF-8), puis UNE ligne de bilan commencant par [LOT n/N], [FIN],
[BLOQUANT] ou [ERREUR].

Code de sortie DE CE SCRIPT (celui de /rag-concepts, lui, reste 3 sur un lot
partiel -- convention du pipeline, inchangee dans run.py) :
    0  lot termine : partiel ([LOT n/N]) OU etape finie ([FIN]) -- c'est la
       ligne de bilan qui dit lequel ; un lot partiel n'est pas une erreur
    1  erreur technique ou prerequis non satisfait ([ERREUR])
    2  BLOQUANT ([BLOQUANT]) : > 5 % de chunks sans concepts, aucun concept...
"""
from __future__ import annotations
# Garde-fou : force l'interpreteur du projet (.venv-rag), voir _rag_lib/venv_guard.py
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(next(p for p in _Path(__file__).resolve().parents if (p / ".claude" / "skills" / "_rag_lib").is_dir()) / ".claude" / "skills" / "_rag_lib"))
import venv_guard  # noqa: F401

import argparse
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUN = Path(__file__).resolve().parent / "run.py"
PYTHON = ROOT / ".venv-rag" / "Scripts" / "python.exe"


def summarize(out: str, returncode: int, batch_size: int, seconds: float) -> tuple[str, int]:
    """(ligne de bilan, code de sortie du script) a partir de la sortie de
    /rag-concepts et de son code de retour. Separee de main() pour etre testable."""
    progress = re.findall(r">>> Progression : (\d+)/(\d+)", out)
    done, total = (int(progress[-1][0]), int(progress[-1][1])) if progress else (0, 0)
    duration = f"{seconds:.0f} s"

    if returncode == 3:
        # Le nombre de chunks restants est celui de la ligne FINALE ("Lot de N
        # chunk(s) traite(s) (S reussi(s)), R restant(s)"), pas celui de la
        # ligne de debut de lot ("Lot en cours : N chunk(s) sur T restant(s)").
        final = re.search(r"(\d+) restant\(s\)", out)
        left = final.group(1) if final else str(max(total - done, 0))
        n_lot = math.ceil(done / batch_size) if done else 0
        n_total = math.ceil(total / batch_size) if total else 0
        return (
            f"[LOT {n_lot}/{n_total}] termine en {duration} : {done}/{total} chunks, {left} restant(s), "
            "controles d'integrite OK -> relancer la meme commande (sans --reset).",
            0,
        )
    if returncode == 0:
        ok = re.search(r"OK: (\d+) mention", out)
        detail = f"{ok.group(1)} mention(s) de concept" if ok else "termine"
        state = "deja fait" if "deja fait" in out else "termine"
        return f"[FIN] /rag-concepts {state} en {duration} : {detail} ({done}/{total} chunks).", 0
    if returncode == 2:
        return f"[BLOQUANT] /rag-concepts arrete en {duration} apres {done}/{total} chunks -- voir le detail ci-dessus. NE PAS enchainer.", 2
    return f"[ERREUR] /rag-concepts a echoue (code {returncode}) en {duration} -- voir le detail ci-dessus.", 1


def main() -> int:
    # Sortie en UTF-8 : sinon Windows ecrit en cp1252 et l'application, qui lit
    # de l'UTF-8, affiche des "?" a la place des accents et des blocs Unicode.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("document", help="document_id, PDF condense ou dossier de travail")
    parser.add_argument("--batch-size", type=int, default=10, help="chunks par lot (defaut 10)")
    parser.add_argument("--reset", action="store_true", help="premier lot seulement : regenere entierement concepts.json")
    args = parser.parse_args()

    cmd = [str(PYTHON), str(RUN), args.document, "--batch-size", str(args.batch_size)]
    if args.reset:
        cmd.append("--reset")

    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    start = time.time()
    # stderr fusionne dans stdout : l'ordre des lignes est conserve et rien ne
    # s'affiche en rouge simplement parce que la bibliotheque ecrit sur stderr.
    proc = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", env=env,
    )
    seconds = time.time() - start

    out = proc.stdout or ""
    print(out, end="" if out.endswith("\n") else "\n")
    line, code = summarize(out, proc.returncode, args.batch_size, seconds)
    print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
