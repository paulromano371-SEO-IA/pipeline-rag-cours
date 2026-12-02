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
"""Suivi de progression simplifié pour le pipeline RAG (par commande, pas par
agent autonome) : un fichier JSON par document (`rag/status.json`), sans
verrou inter-processus (usage séquentiel, une commande à la fois).

Étapes suivies : extraction, nottext, chunking, indexation_vectorielle,
extraction_concepts, graphe.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

STAGES = ["extraction", "nottext", "chunking", "indexation_vectorielle", "extraction_concepts", "graphe"]

STATUS_FILENAME = "status.json"


def status_path(work_dir: Path) -> Path:
    return Path(work_dir) / STATUS_FILENAME


def load_status(work_dir: Path) -> dict:
    path = status_path(work_dir)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_status(work_dir: Path, data: dict) -> None:
    path = status_path(work_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def is_done(work_dir: Path, stage: str) -> bool:
    data = load_status(work_dir)
    entry = data.get(stage)
    return bool(entry and entry.get("status") == "done")


def mark_stage(work_dir: Path, stage: str, status: str, *, detail: str = "", **metadata) -> None:
    if stage not in STAGES:
        raise ValueError(f"étape inconnue {stage!r}, attendu l'une de {STAGES}")
    if status not in ("done", "failed"):
        raise ValueError(f"statut inconnu {status!r}, attendu 'done' ou 'failed'")

    data = load_status(work_dir)
    data[stage] = {
        "status": status,
        "detail": detail,
        "metadata": metadata,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    save_status(work_dir, data)
