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
"""Sous-étape « liens » de etape3_links : proposition par paire, critique indépendante, validation par le code,
tranchage et quotas.

- call_pair : un appel `claude -p` par paire (source EN ENTIER dans le system, cible dans l'entrée).
- critic    : second appel, indépendant, qui vérifie que chaque ancre NOMME le sujet de la page cible.
- validate  : le code vérifie l'ancre et la citation mot pour mot, puis le niveau et l'adéquation.
- select    : tranche entre cibles concurrentes et applique les quotas.

Chaque réponse LLM est mise en cache (WORK_DIR/links_cache.json, clé = hash du texte + prompt + modèle + effort).
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass

import commun
from commun import ClaudeCodeCallError, MAX_FORMAT_RETRIES, strip_code_fence
from lib import journal
from lib.article import Article, STOP, find_anchor, norm_text, sentence_around, stem_words

TIME_LIMIT_S = 450          # une invocation reste sous la limite de 10 min du premier plan
STARTED = time.time()
MAX_LINKS_PER_SOURCE = 12
CACHE_PATH = commun.WORK_DIR / "links_cache.json"
SYSTEM = commun.lire_prompt("etape3_proposition.md")
CRITIC_SYSTEM = commun.lire_prompt("etape3_critique.md")


class TimeUp(Exception):
    pass


def check_time() -> None:
    if time.time() - STARTED > TIME_LIMIT_S:
        raise TimeUp()


def charger_cache() -> dict:
    return commun.load_json(CACHE_PATH, {})


def sauver_cache(cache: dict) -> None:
    commun.save_json(CACHE_PATH, cache)


def source_block(src: Article) -> str:
    paras = "\n\n".join(f"[{i}] ({src.para_section[i] or 'introduction'}) {p}" for i, p in enumerate(src.paragraphs))
    return f"=== ARTICLE SOURCE : {src.title} ===\n\n{paras}"


def build_prompt(tgt: Article, shared: list[dict]) -> str:
    hints = "; ".join(f"{x['concept_cible']} (≈ « {x['concept_source']} » dans la source)" if x["via"] == "soft"
                      else x["concept_cible"] for x in shared[:8])
    return (f"=== ARTICLE CIBLE ===\nExpression de recherche d'origine : {tgt.expression or tgt.title}\n"
            f"Titre : {tgt.title}\n"
            f"Concepts que la source mentionne et que la cible traite en profondeur (repérés par le graphe, "
            f"à titre d'indice) : {hints}\n\nTexte intégral :\n{tgt.outline}")


def call_pair(src: Article, tgt: Article, shared: list[dict], cache: dict) -> dict | None:
    # La source (identique pour toutes les cibles d'une même source) part dans le system prompt ; la cible dans l'entrée.
    system = SYSTEM + "\n\n" + source_block(src)
    prompt = build_prompt(tgt, shared)
    key = commun.sha(system + prompt + commun.MODEL + commun.EFFORT)
    if key in cache:
        journal.cache_hit("proposition_lien", etape="liens", article=src.folder, cible=tgt.folder)
        return cache[key]
    check_time()
    last = ""
    with journal.bloc("proposition_lien", etape="liens", article=src.folder, cible=tgt.folder):
        for attempt in range(MAX_FORMAT_RETRIES + 1):
            extra = f"\n\nATTENTION, ta réponse précédente était invalide : {last}" if last else ""
            try:
                obj = json.loads(strip_code_fence(commun.appel_claude(system, prompt + extra, timeout=400)))
                if not isinstance(obj.get("links"), list):
                    raise ValueError("champ « links » absent")
                cache[key] = {"links": obj["links"], "motif": str(obj.get("aucun_motif", "")).strip()}
                sauver_cache(cache)
                return cache[key]
            except (ClaudeCodeCallError, json.JSONDecodeError, ValueError, TypeError, AttributeError) as exc:
                last = str(exc)[:200]
                print(f"  essai {attempt + 1} invalide ({src.folder[:25]} -> {tgt.folder[:25]}) : {last}", file=sys.stderr)
    return None


def critic(src: Article, cands: list["Link"], arts: dict, cache: dict) -> dict[int, tuple[bool, str]]:
    if not cands:
        return {}
    blocks = []
    for i, l in enumerate(cands, 1):
        t = arts[l.target]
        sent = sentence_around(src.paragraphs[l.para_idx], l.start, l.end)
        blocks.append(f"=== LIEN {i} ===\nAncre : « {l.anchor} »\nPhrase de la source : {sent}\n"
                      f"Page cible : {t.title}\nExpression de recherche de la page : {t.expression or t.title}\n"
                      f"Rubriques de la page : {' | '.join(h[3:] for h in t.outline.split(chr(10) * 2) if h.startswith('## '))}\n"
                      f"Début de la page : {' '.join(t.paragraphs[:2])[:600]}")
    prompt = "\n\n".join(blocks)
    key = commun.sha(CRITIC_SYSTEM + prompt + commun.MODEL + commun.EFFORT)
    if key not in cache:
        check_time()
        last = ""
        with journal.bloc("critique_liens", etape="liens", article=src.folder, nb_liens=len(cands)):
            for attempt in range(MAX_FORMAT_RETRIES + 1):
                try:
                    obj = json.loads(strip_code_fence(commun.appel_claude(CRITIC_SYSTEM, prompt, timeout=400)))
                    got = {int(v["id"]): (bool(v["ok"]), str(v.get("motif", ""))) for v in obj["verdicts"]}
                    if set(got) >= set(range(1, len(cands) + 1)):
                        cache[key] = {str(k): list(v) for k, v in got.items()}
                        sauver_cache(cache)
                        break
                    last = "verdicts manquants"
                except (ClaudeCodeCallError, json.JSONDecodeError, ValueError, TypeError, KeyError, AttributeError) as exc:
                    last = str(exc)[:200]
                print(f"  critique : essai {attempt + 1} invalide : {last}", file=sys.stderr)
            else:
                raise ClaudeCodeCallError(f"critique inexploitable : {last}")
    else:
        journal.cache_hit("critique_liens", etape="liens", article=src.folder, nb_liens=len(cands))
    return {int(k): (v[0], v[1]) for k, v in cache[key].items()}


@dataclass
class Link:
    target: str
    para_idx: int
    start: int
    end: int
    anchor: str
    niveau: str
    preuve: str
    adequation: int
    reason: str
    pair_score: float


def validate(src: Article, tgt: Article, raw: list, pair_score: float) -> tuple[list[Link], list[str]]:
    ok, errs = [], []
    tnorm = norm_text(tgt.outline + " " + tgt.title)
    for it in raw:
        try:
            pi, anchor = int(it["paragraph"]), str(it["anchor"]).strip()
            niveau, preuve, adq = str(it["niveau"]), str(it["preuve_cible"]).strip(), int(it["adequation"])
        except (KeyError, TypeError, ValueError):
            errs.append(f"entrée invalide : {str(it)[:80]}"); continue
        if not 0 <= pi < len(src.paragraphs):
            errs.append(f"paragraphe hors limites : {pi}"); continue
        words = anchor.split()
        if not 1 <= len(words) <= 7 or all(w in STOP for w in stem_words(anchor)) or any(ch.isdigit() for ch in anchor) and len(words) == 1:
            errs.append(f"ancre inadmissible : « {anchor} »"); continue
        pos = find_anchor(src.paragraphs[pi], anchor)
        if pos < 0:
            errs.append(f"ancre absente du paragraphe {pi} : « {anchor} »"); continue
        if niveau != "central":
            errs.append(f"niveau « {niveau} » : le sujet n'est pas celui de la page cible"); continue
        if len(preuve.split()) < 3 or norm_text(preuve) not in tnorm:
            errs.append(f"citation absente de la cible : « {preuve[:60]} »"); continue
        if adq < 3:
            errs.append(f"adéquation {adq} < 3"); continue
        ok.append(Link(tgt.folder, pi, pos, pos + len(anchor), src.paragraphs[pi][pos:pos + len(anchor)], niveau, preuve, adq,
                       str(it.get("reason", "")).strip(), pair_score))
    return ok, errs


def select(links: list[Link]) -> list[Link]:
    """Tranche entre cibles concurrentes et applique les quotas."""
    links = sorted(links, key=lambda l: (-l.adequation, -l.pair_score))
    kept: list[Link] = []
    per_t, per_p, anchors = defaultdict(list), Counter(), set()
    for l in links:
        key = stem_words(l.anchor)
        if key in anchors or per_p[l.para_idx] >= 2:
            continue
        if any(k.para_idx == l.para_idx and not (l.end <= k.start or l.start >= k.end) for k in kept):
            continue
        if per_t[l.target]:
            continue  # REGLE ABSOLUE : jamais deux liens de la source vers la même URL cible
        if len(kept) >= MAX_LINKS_PER_SOURCE:
            break
        kept.append(l); per_t[l.target].append(l); per_p[l.para_idx] += 1; anchors.add(key)
    return sorted(kept, key=lambda l: (l.para_idx, l.start))
