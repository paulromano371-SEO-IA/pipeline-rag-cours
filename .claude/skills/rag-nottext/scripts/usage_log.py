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
"""Traçage des tokens consommés par les appels `claude -p` de /rag-nottext.

Format identique à celui de /rag-concepts et /rag-graphe (une ligne JSON par
appel réussi dans `rag_data/work/<document_id>/usage.jsonl`) :

    {"date", "source", "etape", "document", "total_cost_usd", "usage", "model_usage", "duration_ms"}

- date     : horodatage UTC, ISO 8601, à la seconde
- source   : "claude_cli" (même valeur que /rag-concepts et /rag-graphe)
- etape    : "rag-nottext"
- document : document_id (ajouté à l'écriture du fichier)
- le reste vient de `claude -p` (voir `_claude_code_client.run_claude_code(meta=...)`)

Ce module ne touche jamais au client partagé `_claude_code_client.py`.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


def record_usage(sink: list | None, meta: dict) -> None:
    """Ajoute à `sink` l'usage d'UN appel `claude -p` (no-op si `sink` est None).

    Un appel sans usage renvoyé (meta vide) n'est pas journalisé."""
    if sink is None or not meta:
        return
    sink.append({
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "claude_cli",
        "etape": "rag-nottext",
        **meta,
    })


def append_usage_file(path: Path, document_id: str, records: list[dict]) -> None:
    """Ajoute `records` à `path` (usage.jsonl), une ligne JSON par appel.
    `document` est inséré juste après `etape`, comme dans /rag-graphe.
    Ne réécrit jamais les lignes existantes : un lot relancé s'ajoute à la suite."""
    if not records:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for record in records:
            line = {
                "date": record["date"],
                "source": record["source"],
                "etape": record["etape"],
                "document": document_id,
                **{k: v for k, v in record.items() if k not in ("date", "source", "etape")},
            }
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
