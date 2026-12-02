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
"""
Etape 0 de /publish-maillage : liste les articles dont le maillage est a publier.

Lecture seule : ce script ne cree, ne modifie et ne supprime rien.

Usage :
    python Etape0_lister_a_publier.py             (liste complete)
    python Etape0_lister_a_publier.py publiable   (seulement Status WP publish ET au moins 1 lien)

Regle de selection (identique a l'ancienne --list de publish_maillage.py).
Un article est liste si, pour son dossier rag_data/content/work/<slug>/ :
- le rapport /maillage existe : rag_data/maillage/work/<slug>/<slug>.json ET <slug>.md ;
- l'article est publie : rag_data/content/published/<slug>.json existe ;
- aucun lien n'est encore pose : pas de rag_data/maillage/published/<slug>.json
  contenant au moins un lien "status": "pose" ;
- l'article est publie sur WordPress en status "draft" ou "publish".

Les articles dont le rapport propose 0 lien sont listes aussi : c'est
publish_maillage.py qui indique ensuite qu'il n'y a rien a publier.

Sortie stable, reparsable :
    NB_A_PUBLIER: <nombre>
    <numero>. <slug> [<n> lien(s)] [Status WP : <statut>]   (une ligne par article, ordre alphabetique)

Le statut WordPress (draft, publish...) est lu par lots de 50 slugs (une requete par lot, lecture seule) ;
si WordPress est injoignable, le statut affiche est "inconnu" et la liste reste affichee.
"""
import json
import sys
from urllib.parse import urlparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # scripts/ -> publish-maillage/ -> skills/ -> .claude/ -> racine
CONTENT_DIR = ROOT / "rag_data" / "content" / "work"
CONTENT_PUBLISHED_DIR = ROOT / "rag_data" / "content" / "published"  # un <slug>.json present = article publie
MAILLAGE_DIR = ROOT / "rag_data" / "maillage"
WORK_DIR = MAILLAGE_DIR / "work"  # rapports de /maillage : work/<slug>/<slug>.json et .md
PUBLISHED_DIR = MAILLAGE_DIR / "published"  # traces de /publish-maillage : published/<slug>.json


def liens_deja_poses(slug: str) -> bool:
    """Trace published/<slug>.json avec au moins un lien pose."""
    trace = PUBLISHED_DIR / f"{slug}.json"
    return trace.exists() and any(l.get("status") == "pose"
                                  for l in json.loads(trace.read_text(encoding="utf-8")).get("liens", []))


LOT = 50  # nombre de slugs interroges par requete WordPress


def statuts_wordpress(wp_slugs: list[str]) -> dict[str, str]:
    """Statut WordPress {slug_wp: statut}, par lots de LOT slugs. Lecture seule ; {} si WordPress est injoignable."""
    try:
        import requests
        import publish_maillage as pm  # meme dossier : fournit load_wp_config() (.env de /publish-content)
        cfg = pm.load_wp_config()
        resultat: dict[str, str] = {}
        for i in range(0, len(wp_slugs), LOT):
            lot = wp_slugs[i:i + LOT]
            resp = requests.get(f"{cfg['WP_URL']}/wp-json/wp/v2/posts",
                                params={"slug": ",".join(lot), "status": "any", "per_page": LOT,
                                        "_fields": "slug,status"},
                                auth=(cfg["WP_USER"], cfg["WP_APP_PASSWORD"]), timeout=60)
            resp.raise_for_status()
            resultat.update({p["slug"]: p["status"] for p in resp.json()})
        return resultat
    except BaseException:  # y compris SystemExit de load_wp_config() quand le .env manque
        return {}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    # Argument optionnel "publiable" : filtre la liste aux articles Status WP publish avec au moins 1 lien.
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "publiable"):
        print("Usage: python Etape0_lister_a_publier.py [publiable]")
        sys.exit(2)
    publiable = len(sys.argv) == 2

    entrees = []
    for slug in sorted(p.name for p in CONTENT_DIR.iterdir() if p.is_dir()):
        rapport = WORK_DIR / slug / f"{slug}.json"
        if not (rapport.exists() and (WORK_DIR / slug / f"{slug}.md").exists()):
            continue
        if not (CONTENT_PUBLISHED_DIR / f"{slug}.json").exists() or liens_deja_poses(slug):
            continue
        rapport_json = json.loads(rapport.read_text(encoding="utf-8"))
        # slug WordPress = dernier segment de l'URL du rapport (comme publish_maillage.py) ; sinon le dossier
        wp_slug = urlparse(rapport_json.get("url", "")).path.rstrip("/").rsplit("/", 1)[-1] or slug
        entrees.append((slug, len(rapport_json.get("links", [])), wp_slug))

    # Les critères reflètent la boucle de sélection ci-dessus (rapport, publié, liens_deja_poses) :
    # si l'un d'eux change, ce texte doit être mis à jour.
    print("**Critères de sélection** (un contenu doit remplir les quatre) :")
    print("- son maillage est généré (`rag_data/maillage/work/<slug>/<slug>.json` et `<slug>.md` existent) ;")
    print("- son article est publié (`rag_data/content/published/<slug>.json` existe) ;")
    print("- aucun lien n'est encore posé (pas de `rag_data/maillage/published/<slug>.json` avec un lien `\"pose\"`) ;")
    print("- son article est publié sur WordPress en status `draft` ou `publish`.")
    # Rappel des effets de la fin de la commande (publish_maillage.py) : à tenir à jour avec ce script.
    print("\n**Après publication d'un article** :")
    print("- les liens sont insérés dans l'article en ligne sur WordPress, son statut est inchangé ;")
    print("- le contenu d'origine est sauvegardé dans `rag_data/maillage/backup/` ;")
    print("- `rag_data/maillage/published/<slug>.json` est créé : l'article sort de cette liste ;")
    print("- `rag_data/maillage/INDEX.md` est mis à jour : « Liens publiés » passe à Oui.")
    print()
    statuts = statuts_wordpress([wp for _, _, wp in entrees])
    # Le score ne compte que les articles reellement publiables : en ligne (statut publish) et avec au moins 1 lien.
    if publiable:
        entrees = [e for e in entrees if e[1] > 0 and statuts.get(e[2]) == 'publish']
    nb_publiables = sum(1 for _, nb, wp in entrees if nb > 0 and statuts.get(wp) == 'publish')
    print(f"NB_A_PUBLIER: {nb_publiables} articles avec un status WP publish et un nombre de liens supérieur à 0")
    for n, (slug, nb, wp_slug) in enumerate(entrees, 1):
        print(f"{n}. {slug} [{nb} lien(s)] [Status WP : {statuts.get(wp_slug, 'inconnu')}]")
    if not publiable:
        print("\nPour ne lister que les articles au Status WP `publish` avec au moins 1 lien : `/publish-maillage publiable`.")


if __name__ == "__main__":
    main()
