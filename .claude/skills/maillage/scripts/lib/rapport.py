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
"""Sous-étape « rapport » de etape3_links : écrit le rapport d'un article (.md lisible, .json exploitable)
et l'index rag_data/maillage/INDEX.md. Aucun appel Claude ici.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime

import commun
from lib.article import Article, sentence_around
from lib.liens import Link


def write_report(src: Article, arts: dict, kept: list[Link], examined: list[dict]) -> None:
    byt = defaultdict(list)
    for l in kept:
        byt[l.target].append(l)
    L = [f"# Maillage interne — {src.title}", "",
         f"- Article source : `{src.slug}`", f"- URL : {src.url or '(non publié / inconnu)'}",
         f"- {len(kept)} liens proposés vers {len(byt)} articles ({len(examined)} cibles lues en entier)", "",
         "## Liens proposés", ""]
    if not kept:
        L += ["Aucun lien n'a passé la grille de pertinence.", ""]
    for tid in sorted(byt, key=lambda x: arts[x].title):
        t = arts[tid]
        L += [f"### → {t.title}", "", f"URL cible : {t.url or t.slug}  ",
              f"Intention de la page : {t.expression or t.title}", ""]
        for i, l in enumerate(byt[tid], 1):
            L += [f"**{i}. Ancre : « {l.anchor} »** — adéquation {l.adequation}/5 ({l.niveau})", "",
                  f"- Pourquoi : {l.reason}",
                  f"- Preuve dans la cible : « {l.preuve} »",
                  f"- Section : {src.para_section[l.para_idx] or '(introduction)'}",
                  f"- Contexte : {sentence_around(src.paragraphs[l.para_idx], l.start, l.end)}", ""]
    L += ["## Cibles lues sans lien", ""]
    for e in examined:
        if e["target"] not in byt:
            L.append(f"- {arts[e['target']].title} (score de paire {e['score']:.2f}) — {e['motif'] or 'aucun lien assez solide'}")
    if not any(e["target"] not in byt for e in examined):
        L.append("- (aucune)")
    dossier = commun.WORK_DIR / src.folder
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / f"{src.folder}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (dossier / f"{src.folder}.json").write_text(json.dumps({
        "source": src.slug, "url": src.url,
        "links": [{"target": arts[l.target].slug, "target_url": arts[l.target].url, "anchor": l.anchor,
                   "section": src.para_section[l.para_idx], "paragraph_index": l.para_idx,
                   "context": sentence_around(src.paragraphs[l.para_idx], l.start, l.end),
                   "adequation": l.adequation, "niveau": l.niveau, "preuve_cible": l.preuve, "reason": l.reason}
                  for l in kept],
        "cibles_examinees": [{"target": arts[e["target"]].slug, "score_paire": e["score"], "motif_sans_lien": e["motif"],
                              "propositions_rejetees": e["rejets"]} for e in examined]},
        ensure_ascii=False, indent=2), encoding="utf-8")


def write_index(arts: list[Article]) -> None:
    """INDEX.md : une ligne par article (date + heure, source, liens, cibles, adéquation ≥ 4), plus récent en premier.

    Trois colonnes Oui/Non, lues sur le disque à chaque écriture :
    - Fichiers d'indexation : work/<slug>/chunks.json et state.json présents ;
    - Fichiers de maillage : work/<slug>/<slug>.md et <slug>.json présents ;
    - Liens publiés : published/<slug>.json présent avec au moins un lien posé (écrit par /publish-maillage).

    Date = date du rapport s'il existe, sinon date du dossier de travail. Article sans rapport : colonnes à « — ».
    """
    rows = []
    for a in arts:
        dossier = commun.WORK_DIR / a.folder
        if not dossier.exists():  # article pas encore passé par build_index : absent de l'index
            continue
        rapport = dossier / f"{a.folder}.json"
        analyse = rapport.exists() and "cibles_examinees" in commun.load_json(rapport, {})
        when = datetime.fromtimestamp((rapport if analyse else dossier).stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        if analyse:
            links = commun.load_json(rapport, {})["links"]
            cols = f"{len(links)} | {len({l['target'] for l in links})} | {sum(l['adequation'] >= 4 for l in links)}"
        else:
            cols = "— | — | —"
        indexation = (dossier / "chunks.json").exists() and (dossier / "state.json").exists()
        maillage = (dossier / f"{a.folder}.md").exists() and rapport.exists()
        pub = commun.PUBLISHED_DIR / f"{a.folder}.json"
        publie = pub.exists() and any(l.get("status") == "pose" for l in commun.load_json(pub, {}).get("liens", []))
        oui_non = lambda ok: "Oui" if ok else "Non"
        cols += f" | {oui_non(indexation)} | {oui_non(maillage)} | {oui_non(publie)}"
        rows.append((when, f"| {when} | `{a.folder}` | {cols} |"))
    rows.sort(key=lambda r: r[0], reverse=True)
    head = ["# Maillage interne — index des rapports", "", f"Articles analysés : **{len(rows)}**", "",
            "| Mis à jour | Article source | Liens proposés | Cibles distinctes | Adéquation ≥ 4 "
            "| Fichiers d'indexation | Fichiers de maillage | Liens publiés |", "|---|---|---|---|---|---|---|---|"]
    (commun.MAILLAGE_DIR / "INDEX.md").write_text("\n".join(head + [r[1] for r in rows]) + "\n", encoding="utf-8")
