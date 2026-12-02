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
"""Copie de `_rag_lib/concepts.py::extract_concepts`, avec journal des tokens.

Pourquoi une copie : `extract_concepts` est aussi utilisée ailleurs ; on ne la
modifie donc pas. Cette version passe par `commun.call_claude`, qui écrit une
ligne dans `usage.jsonl` à chaque appel réussi.

Le prompt et le parsing sont ceux de `concepts.py` (importés, non recopiés).
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))  # dossier scripts/ (pour commun.py)

from commun import call_claude
from concepts import (  # noqa: E402  (commun.py ajoute _rag_lib au chemin)
    ConceptExtractionError,
    ConceptMention,
    _SYSTEM_PROMPT,
    _parse_concepts,
)
from _claude_code_client_systemfile import ClaudeCodeCallError

ETAPE = "rag-concepts"


def extraire_concepts(
    chunk_text: str, *, document_id: str, dossier: _Path
) -> list[ConceptMention]:
    try:
        return call_claude(
            _SYSTEM_PROMPT,
            chunk_text,
            _parse_concepts,
            document_id=document_id,
            etape=ETAPE,
            dossier=dossier,
        )
    except ClaudeCodeCallError as exc:
        raise ConceptExtractionError(str(exc)) from exc
