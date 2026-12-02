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
"""Copie de `rag-concepts/scripts/lib/extraire_concepts.py`, adaptée au maillage.

Ce que fait la copie : extraire les concepts d'un chunk avec Claude, comme `_rag_lib/concepts.py::extract_concepts`,
mais en passant par le journal du maillage (lib/journal.py), donc les tokens sont tracés.

Ce qui ne change pas par rapport à l'original : le prompt (`_SYSTEM_PROMPT`) et le parsing (`_parse_concepts`)
sont importés depuis `_rag_lib/concepts.py`, et l'appel passe par le même client (`_claude_code_client`).

Ce qui change : le modèle et l'effort par défaut sont ceux du maillage (commun.MODEL, commun.EFFORT),
et l'appel est journalisé via journal.appel_claude.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))  # dossier scripts/ (pour commun.py)

import commun  # noqa: E402  (ajoute _rag_lib au chemin et fixe MODEL / EFFORT)
from lib import journal  # noqa: E402
from concepts import (  # noqa: E402
    ConceptExtractionError,
    ConceptMention,
    _SYSTEM_PROMPT,
    _parse_concepts,
)
from _claude_code_client_systemfile import ClaudeCodeCallError, run_claude_code  # noqa: E402  (système passé par fichier, règle du projet)


def extraire_concepts(
    chunk_text: str, *, model: str | None = None, effort: str | None = None, timeout: int = 120
) -> list[ConceptMention]:
    """Même signature et même comportement que `concepts.extract_concepts`, avec le modèle et l'effort du maillage
    par défaut, et un enregistrement des tokens dans le journal."""
    try:
        result = journal.appel_claude(
            run_claude_code,
            _SYSTEM_PROMPT,
            chunk_text,
            model=model or commun.MODEL,
            effort=effort or commun.EFFORT,
            timeout=timeout,
        )
    except ClaudeCodeCallError as exc:
        raise ConceptExtractionError(str(exc)) from exc

    return _parse_concepts(result)
