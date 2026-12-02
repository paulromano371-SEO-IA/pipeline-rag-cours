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
"""Socle commun de /rag-graphe : modèle Claude, appels `claude -p`, prompts, chemins.

Utilisé par les deux étapes :
- étape 1 (`etape1_resolution.py`) : résolution des mentions d'un document dans le graphe partagé ;
- étape 2 (`etape2_consolidation.py`) : fusion des doublons du graphe partagé.

Les appels Claude passent par `_claude_code_client_systemfile` : le `system` (consignes, identiques
d'un appel à l'autre) est écrit dans un fichier, et seul le message change d'un appel à l'autre,
pour que le cache de prompt se partage entre les appels d'une même étape.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(next(p for p in _Path(__file__).resolve().parents if (p / ".claude" / "skills" / "_rag_lib").is_dir()) / ".claude" / "skills" / "_rag_lib"))
import venv_guard  # noqa: F401

import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import paths
from _claude_code_client_graph import ClaudeCodeCallError, run_claude_code, strip_code_fence  # noqa: F401

MODEL = "claude-haiku-5-5"
EFFORT = "medium"
TIMEOUT_S = 120  # un jugement de paire est court : au-delà, l'appel est tenu pour échoué

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
PROGRESS_FILENAME = "graphe_progress.json"


def load_prompt(name: str) -> str:
    """Texte du prompt de l'étape (le `system` de ses appels Claude)."""
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


_verrou = threading.Lock()  # les arbitrages de l'étape 1 tournent en threads
_nb_appels = 0

# Erreur transitoire : le fichier de configuration de Claude Code (~/.claude.json) est lu
# pendant qu'un autre processus Claude est en train de le réécrire. Une nouvelle tentative
# suffit en général. Les autres erreurs (délai, réponse non-JSON...) ne sont pas relancées.
_MARQUEURS_CONFIG_TRANSITOIRE = ("corrupted", "Unexpected EOF")
_ATTENTES_RELANCE_S = (2, 5, 10)  # 3 relances maximum, avec attente croissante

# Suivi des tokens (même principe que /create-content) : une ligne JSON par appel réussi.
# Défini une fois par l'étape via `definir_usage` ; sans définition, rien n'est écrit.
_verrou_usage = threading.Lock()
_usage_fichier: Path | None = None
_usage_etape = ""
_usage_document = ""


def definir_usage(fichier: Path, etape: str, document: str) -> None:
    """Indique où écrire usage.jsonl (`fichier`), pour quelle étape et quel document."""
    global _usage_fichier, _usage_etape, _usage_document
    _usage_fichier, _usage_etape, _usage_document = fichier, etape, document


def _log_usage(cible: tuple[Path, str, str] | None, meta: dict) -> None:
    """Ajoute une ligne à usage.jsonl : date, étape, document, tokens et coût renvoyés par claude -p.
    `cible` = (fichier usage.jsonl, étape, document_id) ; None = rien à écrire."""
    if cible is None:
        return
    fichier, etape, document = cible
    line = {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "claude_cli", "etape": etape, "document": document, **meta,
    }
    with _verrou_usage:
        fichier.parent.mkdir(parents=True, exist_ok=True)
        with fichier.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")


def appeler_claude(system: str, user_text: str, usage: tuple[Path, str, str] | None = None) -> str:
    """Un appel `claude -p` sans outils. Lève ClaudeCodeCallError si l'appel échoue.

    En cas d'erreur transitoire de configuration (collision d'écriture de ~/.claude.json),
    relance l'appel jusqu'à 3 fois. Chaque tentative est comptée, réussie ou non
    (voir `nombre_appels`). Seules les tentatives réussies sont écrites dans usage.jsonl.
    `usage` : cible explicite (fichier, étape, document) ; sinon celle définie par `definir_usage`."""
    global _nb_appels
    if usage is None and _usage_fichier is not None:
        usage = (_usage_fichier, _usage_etape, _usage_document)
    for tentative in range(len(_ATTENTES_RELANCE_S) + 1):
        with _verrou:
            _nb_appels += 1
        meta: dict = {}
        try:
            result = run_claude_code(system, user_text, model=MODEL, timeout=TIMEOUT_S, effort=EFFORT, meta=meta)
        except ClaudeCodeCallError as exc:
            transitoire = any(marqueur in str(exc) for marqueur in _MARQUEURS_CONFIG_TRANSITOIRE)
            if not transitoire or tentative == len(_ATTENTES_RELANCE_S):
                raise
            attente = _ATTENTES_RELANCE_S[tentative]
            print(f"  relance claude -p dans {attente}s (fichier de configuration transitoirement illisible, tentative {tentative + 2}/{len(_ATTENTES_RELANCE_S) + 1})", file=sys.stderr)
            time.sleep(attente)
        else:
            _log_usage(usage, meta)
            return result


def nombre_appels() -> int:
    """Nombre d'appels `claude -p` lancés par ce processus depuis son démarrage."""
    return _nb_appels


def document_id_of(work_dir: Path) -> str:
    meta_path = work_dir / "meta.json"
    if meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))["document_id"]
    return work_dir.name


def progress_path(work_dir: Path) -> Path:
    """Fichier de reprise de l'étape 1 (chunks déjà liés) dans le dossier de travail du document."""
    return work_dir / PROGRESS_FILENAME
