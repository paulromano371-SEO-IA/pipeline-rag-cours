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
"""Etape 3 de /maillage : pour UN article SOURCE, lit EN ENTIER la source et chacune des cibles retenues
par etape2_pairs.py, propose les liens internes (ancre + cible), et écrit le rapport
rag_data/maillage/work/<slug>/<slug>.md et .json, puis rag_data/maillage/INDEX.md.

Principe (détaillé dans lib/liens.py) : un appel `claude -p` par paire, puis une critique indépendante, puis
validation par le code (ancre et citation existent mot pour mot), tranchage et quotas.
La boucle « --all » n'est pas ici : /maillage la fait en appelant ce script article par article.

Usage:
    etape3_links.py <slug | numero> [--show-pairs] [--max-targets N]
    etape3_links.py --index            regénère INDEX.md seul, sans appel LLM ni réseau
  --show-pairs : affiche les paires de la source (titre numéroté, source, nombre de cibles, puces), SANS
                 aucun appel LLM, puis s'arrête.
Codes de sortie : 0 terminé, 1 erreur d'usage, 2 échec d'appel, 3 temps écoulé (relancer la même commande).
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun  # noqa: E402
from commun import ClaudeCodeCallError  # noqa: E402
from lib import liens  # noqa: E402
from lib.article import Article, load_article  # noqa: E402
from lib.liens import Link, TimeUp  # noqa: E402
from lib.rapport import write_index, write_report  # noqa: E402

WP_API = "https://www.ranksignal.fr/wp-json/wp/v2/posts"


def fetch_urls() -> dict[str, str]:
    urls, page = {}, 1
    while True:
        try:
            req = urllib.request.Request(f"{WP_API}?per_page=100&page={page}&_fields=slug,link",
                                         headers={"User-Agent": "internal-linking/1.0"})
            data = json.load(urllib.request.urlopen(req, timeout=20))
        except Exception:
            break
        urls.update({p["slug"]: p["link"] for p in data})
        if len(data) < 100:
            break
        page += 1
    return urls


def cibles_publiees(pairs: list[dict], arts: dict[str, Article]) -> list[dict]:
    """Garde les paires dont la cible a une URL WordPress : une cible non publiée n'est jamais proposée."""
    return [p for p in pairs if arts[p["target"]].url]


def cibles_de(src: Article, arts: dict, max_targets: int | None) -> list[dict]:
    pairs = cibles_publiees(commun.load_json(commun.PAIRS_DIR / f"{src.folder}.json", {"targets": []})["targets"], arts)
    return pairs[:max_targets] if max_targets else pairs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("which", nargs="?", default=None, help="slug ou numéro de l'article (ordre alphabétique)")
    ap.add_argument("--max-targets", type=int, default=None, help="limite le nombre de cibles lues par source")
    ap.add_argument("--show-pairs", action="store_true", help="affiche les paires et le coût estimé, sans appel LLM")
    ap.add_argument("--index", action="store_true", help="regénère INDEX.md seul, sans appel LLM ni réseau")
    args = ap.parse_args()

    dossiers = commun.dossiers_articles()
    arts_list = [load_article(d) for d in dossiers]
    arts = {a.folder: a for a in arts_list}
    if args.index:
        write_index(arts_list)
        print(f"INDEX.md regenere : {commun.MAILLAGE_DIR / 'INDEX.md'}")
        return 0
    if not args.which:
        print("ERREUR: indique un slug ou un numéro", file=sys.stderr)
        return 1
    if args.which.isdigit() and 1 <= int(args.which) <= len(arts_list):
        src = arts_list[int(args.which) - 1]
    elif args.which in arts:
        src = arts[args.which]
    else:
        print(f"ERREUR: article inconnu : {args.which}", file=sys.stderr)
        return 1
    if not (commun.PAIRS_DIR / f"{src.folder}.json").exists():
        print("ERREUR: paires introuvables — lance d'abord etape2_pairs.py", file=sys.stderr)
        return 1

    urls = fetch_urls()
    if not urls:
        print("ERREUR: aucune URL WordPress récupérée (API injoignable ?) : arrêt, aucun rapport écrit", file=sys.stderr)
        return 1
    for a in arts_list:
        a.url = urls.get(a.slug, "")
    src.url = urls.get(src.slug, "")

    pairs = cibles_de(src, arts, args.max_targets)
    print(f"{1 + len(pairs)} article(s) lus en entier : 1 source(s) + {len(pairs)} paire(s) source-cible "
          f"(corpus : {len(arts_list)} articles, {sum(1 for a in arts_list if a.url)} URL WordPress résolues)")
    if args.show_pairs:
        # Mise en forme markdown à relayer telle quelle (titre « ## N. titre », avec l'espace obligatoire).
        print(f"\n## {arts_list.index(src) + 1}. {src.title}")
        print(f"Source : {src.url or src.slug}")
        print(f"{len(pairs)} cible(s)\n")
        for p in pairs:
            tgt = arts[p["target"]]
            concepts = ", ".join(x["concept_cible"] for x in p["shared"][:5])
            print(f"- **{p['score']:.2f}** — {tgt.title} — {tgt.url or tgt.slug}  ")
            print(f"  concepts : {concepts}")
        return 0

    cache = liens.charger_cache()
    try:
        all_links: list[Link] = []
        examined = []
        incomplete = False
        for p in pairs:
            tgt = arts[p["target"]]
            res = liens.call_pair(src, tgt, p["shared"], cache)
            if res is None:
                incomplete = True
                continue
            ok, errs = liens.validate(src, tgt, res["links"], p["score"])
            all_links += ok
            examined.append({"target": tgt.folder, "score": p["score"], "motif": res["motif"], "rejets": errs})
            print(f"  {src.folder[:30]} -> {tgt.folder[:30]} : {len(ok)} lien(s) valide(s), {len(errs)} rejet(s)")
        if incomplete:
            print(f"[{src.folder}] incomplet (appel en échec) : pas de rapport", file=sys.stderr)
            return 2
        try:
            verdicts = liens.critic(src, all_links, arts, cache)
        except ClaudeCodeCallError as exc:
            print(f"[{src.folder}] critique en échec ({exc}) : pas de rapport", file=sys.stderr)
            return 2
        survivors = []
        for i, l in enumerate(all_links, 1):
            ok_, motif = verdicts.get(i, (False, "pas de verdict"))
            if ok_:
                survivors.append(l)
            else:
                for e in examined:
                    if e["target"] == l.target:
                        e["rejets"].append(f"critique : « {l.anchor} » n'est pas le nom du sujet de la page ({motif})")
                print(f"  critique : « {l.anchor} » -> {l.target[:30]} ECARTE ({motif})")
        kept = liens.select(survivors)
        write_report(src, arts, kept, examined)
        write_index(arts_list)
        print(f"[{src.folder}] {1 + len(pairs)} article(s) lus (1 source + {len(pairs)} cible(s)), {len(kept)} liens retenus vers {len({l.target for l in kept})} articles "
              f"-> rag_data/maillage/work/{src.folder}/{src.folder}.md")
    except TimeUp:
        print("Temps d'invocation écoulé (progression en cache) : relance exactement la même commande pour continuer.")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
