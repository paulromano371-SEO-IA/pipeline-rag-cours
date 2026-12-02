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
"""Socle commun de /rag-concepts : appel `claude -p` + journal des tokens.

Chaque appel réussi ajoute une ligne dans `rag_data/work/<document_id>/usage.jsonl`
(tokens, cache, coût renvoyés par `claude -p`). Même principe que
`create-content/scripts/commun.py`.

Un seul essai par appel : pas de réessai, comme l'extraction d'origine.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "_rag_lib"))
import venv_guard  # noqa: F401

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from _claude_code_client_systemfile import run_claude_code

MODEL = "claude-haiku-5-5"
EFFORT = "medium"
TIMEOUT_S = 120


def _log_usage(document_id: str, etape: str, meta: dict, dossier: Path) -> None:
    """Ajoute une ligne JSON dans <dossier>/usage.jsonl."""
    line = {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "claude_cli",
        "etape": etape,
        "document": document_id,
        **meta,
    }
    path = dossier / "usage.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def call_claude(
    system: str,
    user_text: str,
    parse: Callable[[str], object],
    *,
    document_id: str,
    etape: str,
    dossier: Path,
):
    """Appel `claude -p` + journalisation des tokens + parsing.

    Une erreur de l'appel (`ClaudeCodeCallError`) remonte telle quelle.
    Le journal est écrit dès que l'appel a réussi, avant le parsing :
    les tokens sont consommés même si la réponse est ensuite jugée inexploitable.
    """
    meta: dict = {}
    raw = run_claude_code(system, user_text, model=MODEL, timeout=TIMEOUT_S, meta=meta, effort=EFFORT)
    _log_usage(document_id, etape, meta, dossier)
    return parse(raw)
