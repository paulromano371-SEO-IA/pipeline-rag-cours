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
"""Socle commun de /maillage : chemins, appels `claude -p`, utilitaires partagés par les étapes.

- Tous les appels `claude -p` passent par `appel_claude` : modèle MODEL et effort EFFORT imposés,
  système passé par fichier (`_claude_code_client_systemfile`), chaque appel journalisé (lib/journal.py).
- Les prompts des étapes qui appellent Claude vivent dans scripts/prompts/ (lire_prompt).
- Les sous-étapes vivent dans scripts/lib/.
"""
from __future__ import annotations

# Sortie propre : pas d'avertissements techniques ni de barres de chargement dans ce qui est relayé à l'utilisateur.
import os as _os
import sys as _sys
import warnings as _warnings
from pathlib import Path as _Path

_warnings.filterwarnings("ignore")
for _k, _v in (("TQDM_DISABLE", "1"), ("HF_HUB_DISABLE_PROGRESS_BARS", "1"), ("HF_HUB_VERBOSITY", "error"),
               ("TRANSFORMERS_VERBOSITY", "error"), ("HF_HUB_DISABLE_TELEMETRY", "1")):
    _os.environ.setdefault(_k, _v)

_ROOT = next(p for p in _Path(__file__).resolve().parents if (p / ".claude" / "skills" / "_rag_lib").is_dir())
_sys.path.insert(0, str(_ROOT / ".claude" / "skills" / "_rag_lib"))
import venv_guard  # noqa: F401,E402

import hashlib  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

from _claude_code_client_systemfile import (  # noqa: E402
    ClaudeCodeCallError, MAX_FORMAT_RETRIES, run_claude_code, strip_code_fence,
)
from lib import journal  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

# ---------------------------------------------------------------- chemins
ROOT = _ROOT
CONTENT_DIR = ROOT / "rag_data" / "content" / "work"                  # articles : <slug>/article.md
CONTENT_PUBLISHED_DIR = ROOT / "rag_data" / "content" / "published"   # état WordPress : <slug>.json
MAILLAGE_DIR = ROOT / "rag_data" / "maillage"
WORK_DIR = MAILLAGE_DIR / "work"            # rapports : work/<slug>/<slug>.md et .json
PAIRS_DIR = MAILLAGE_DIR / "pairs"          # paires source -> cibles (etape2)
PUBLISHED_DIR = MAILLAGE_DIR / "published"  # traces de /publish-maillage : published/<slug>.json
PROMPTS_DIR = _Path(__file__).resolve().parent / "prompts"

# ---------------------------------------------------------------- modèle
MODEL = "claude-haiku-5-5"
EFFORT = "medium"


def appel_claude(system: str, texte: str, *, timeout: int, model: str | None = None, effort: str | None = None) -> str:
    """Un appel `claude -p` (modèle et effort du maillage par défaut), journalisé. Lève ClaudeCodeCallError en cas d'échec."""
    return journal.appel_claude(run_claude_code, system, texte, model=model or MODEL, effort=effort or EFFORT,
                                timeout=timeout)


def lire_prompt(nom: str) -> str:
    """Texte d'un prompt de scripts/prompts/, lu tel quel (les octets déterminent le cache de prompt)."""
    return (PROMPTS_DIR / nom).read_text(encoding="utf-8")


# ---------------------------------------------------------------- utilitaires
def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def load_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save_json(path: Path, data, indent: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")


def dossiers_articles() -> list[Path]:
    """Tous les dossiers de rag_data/content/work/ contenant un article.md, dans l'ordre alphabétique.
    Le numéro d'un article = son rang dans cette liste (1 = le premier)."""
    return sorted(d for d in CONTENT_DIR.iterdir() if (d / "article.md").exists())


def titre_article(dossier: Path) -> str:
    """Champ `title` du frontmatter de article.md (à défaut, le nom du dossier)."""
    texte = (dossier / "article.md").read_text(encoding="utf-8")
    m = re.search(r"^title:\s*\"?(.*?)\"?\s*$", texte.split("\n---", 1)[0], re.M)
    return m.group(1) if m else dossier.name


def publie(slug: str) -> bool:
    """Article publié sur WordPress : rag_data/content/published/<slug>.json"""
    return load_json(CONTENT_PUBLISHED_DIR / f"{slug}.json", {})


def a_rapport(slug: str) -> bool:
    """Rapport de maillage présent : work/<slug>/<slug>.md."""
    return (WORK_DIR / slug / f"{slug}.md").exists()
