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
"""Lecture des articles et outils de texte pour etape3_links : article source/cible, ancres, phrases.

Aucun appel Claude ici. Le texte lu est celui de article.md, débarrassé du frontmatter, des commentaires,
des formules, du code et du Sommaire (voir load_article).
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

STOP = set("""a au aux avec ce ces cet cette dans de des du elle en et il ils je la le les leur leurs lui ma mais me
meme mes moi mon ne nos notre nous on ou par pas pour qu que qui sa se ses si son sur ta te tes toi ton tu un une
vos votre vous est sont etre avoir fait faire peut plus moins tres aussi comme donc alors car ni y d l s n c j m t""".split())


def norm_char(c: str) -> str:
    if c in "’‘`´":
        return "'"
    d = unicodedata.normalize("NFD", c)
    return d[0].lower() if d else c.lower()


def norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", "".join(norm_char(c) for c in text)).strip()


def stem(tok: str) -> str:
    return tok[:-1] if len(tok) > 3 and tok[-1] in "sx" else tok


def stem_words(text: str) -> tuple[str, ...]:
    return tuple(stem("".join(norm_char(c) for c in m.group())) for m in re.finditer(r"[A-Za-zÀ-ÿŒœ0-9]+", text))


def clean(s: str) -> str:
    s = re.sub(r"<!--.*?-->", "", s)
    s = re.sub(r"\*\*|__|`", "", s)
    return re.sub(r"(?<!\*)\*(?!\*)", "", s)


@dataclass
class Article:
    folder: str
    slug: str
    title: str
    expression: str
    paragraphs: list[str]
    para_section: list[str]
    outline: str            # titres H2 + prose, dans l'ordre : ce que lit le LLM pour une cible
    url: str = ""
    words: int = 0


def load_article(folder: Path) -> Article:
    raw = (folder / "article.md").read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    fm, body = {}, raw
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip().strip("\"'")
        body = m.group(2)
    expression = ""
    if (folder / "dossier.json").exists():
        expression = str(json.loads((folder / "dossier.json").read_text(encoding="utf-8")).get("expression", "")).strip()
    paras, secs, outline = [], [], []
    cur = ""
    in_code = in_math = in_toc = False
    buf: list[str] = []

    def flush():
        if buf:
            p = clean(" ".join(buf)).strip()
            if len(p) > 40:
                paras.append(p)
                secs.append(cur)
                outline.append(p)
            buf.clear()

    for line in body.splitlines():
        st = line.strip()
        if st.startswith("```"):
            flush(); in_code = not in_code; continue
        if in_code:
            continue
        if st.startswith("$$"):
            flush()
            if not (st.endswith("$$") and len(st) > 3):
                in_math = not in_math
            continue
        if in_math:
            continue
        if in_toc:  # le Sommaire = l'étiquette + sa liste de liens : exclu en entier
            if not st or re.match(r"^([-*]|\d+\.)\s+", st):
                continue
            in_toc = False
        if re.match(r"^\*\*Sommaire\*\*\s*:?\s*$", st, re.I):
            flush()
            in_toc = True
            continue
        if st.startswith("#"):  # seuls les vrais titres (balises H) sont exclus ; la FAQ ne l'est jamais
            flush()
            if st.startswith("## "):
                cur = clean(st[3:]).strip()
                outline.append(f"## {cur}")
            continue
        if st.startswith(("![", "|")) or re.match(r"^-{3,}$", st) or not st:
            flush(); continue
        is_item = bool(re.match(r"^([-*]|\d+\.)\s+", st))
        st = re.sub(r"^>\s*", "", st)
        st = re.sub(r"^([-*]|\d+\.)\s+", "", st)
        if is_item:
            flush(); buf.append(st); flush()
        else:
            buf.append(st)
    flush()
    return Article(folder=folder.name, slug=fm.get("slug") or folder.name, title=fm.get("title", folder.name),
                   expression=expression, paragraphs=paras, para_section=secs, outline="\n\n".join(outline),
                   words=sum(len(p.split()) for p in paras))


def link_spans(para: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for m in re.finditer(r"\[[^\]]*\]\([^)]*\)", para)]


def find_anchor(para: str, anchor: str) -> int:
    """Position de `anchor` mot pour mot dans `para` (hors formule $...$ et hors lien existant), ou -1."""
    masked = re.sub(r"\$[^$]*\$", lambda m: " " * len(m.group()), para)
    spans = link_spans(para)
    for m in re.finditer(re.escape(anchor), masked):
        if not any(a <= m.start() < b for a, b in spans):
            return m.start()
    return -1


def sentence_around(para: str, s: int, e: int) -> str:
    a = max(para.rfind(". ", 0, s), para.rfind("? ", 0, s), para.rfind("! ", 0, s))
    a = 0 if a < 0 else a + 2
    cands = [i for i in (para.find(". ", e), para.find("? ", e), para.find("! ", e)) if i >= 0]
    b = min(cands) + 1 if cands else len(para)
    sent, k = para[a:b], s - a
    return sent[:k] + "**" + sent[k:k + (e - s)] + "**" + sent[k + (e - s):]
