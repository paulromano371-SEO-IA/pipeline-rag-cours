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
"""PreToolUse hook (matcher: Bash) — bloque l'exécution en arrière-plan des
scripts des skills du projet.

Ce hook ne bloque QUE l'exécution en arrière-plan (tool_input.run_in_background
== true) d'une commande référençant un dossier .claude/skills/<skill>/ (tous
les skills du projet, sans liste de noms) — la même commande en foreground
reste autorisée normalement.
"""

import json
import re
import sys

# Aucun skill n'est liste par nom : toute commande referencant un dossier
# .claude/skills/<skill>/ est couverte, y compris un skill ajoute plus tard.
_RAG_PATH_RE = re.compile(r"\.claude/skills/[\w.\-]+/", re.IGNORECASE)


def _is_rag_pipeline_command(command: str) -> bool:
    normalized = command.replace("\\", "/")
    return bool(_RAG_PATH_RE.search(normalized))


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    if payload.get("tool_name") != "Bash":
        return 0

    tool_input = payload.get("tool_input") or {}
    if not tool_input.get("run_in_background"):
        return 0

    command = tool_input.get("command") or ""
    if not _is_rag_pipeline_command(command):
        return 0

    reason = (
        "Bloque : ce script d'un skill du projet doit toujours tourner en "
        "foreground, jamais via run_in_background. Selon l'etape, la raison est "
        "la contention des appels internes 'claude -p' (timeout a 120s si la "
        "commande tourne en arriere-plan ou en parallele d'une autre etape) ou "
        "l'ecriture concurrente sur des fichiers/bases partages. Voir la "
        "section Execution du SKILL.md de l'etape concernee. "
        "Relance la meme commande sans run_in_background."
    )
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        },
        "systemMessage": reason,
    }
    print(json.dumps(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
