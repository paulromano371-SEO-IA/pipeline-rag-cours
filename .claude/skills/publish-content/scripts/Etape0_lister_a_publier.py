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
Etape 0 de /publish-content : liste les articles non publies.

Lecture seule : ce script ne cree, ne modifie et ne supprime rien.

Usage (sans argument uniquement) :
    python Etape0_lister_a_publier.py

Sont listes tous les articles non publies : dossier rag_data/content/work/<slug>/
avec article.md ET colonne « Article publié » à Non dans rag_data/content/INDEX.md.
Chacun porte un etat :
- « publiable » : modifie (modification.json avec "modifie": true, ecrit par
  /modify-content) ET optimise (optimisation.json avec "optimise": true, ecrit
  par /optimize-content) ;
- « non publiable » : sinon, avec ce qui manque (non modifié, non optimisé).

Sortie stable, reparsable :
    NB_A_PUBLIER: <nombre d'articles publiables>
    <numero>. <slug> (publiable | non publiable : <modifié|non modifié>, <optimisé|non optimisé>)   (une ligne par article)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # scripts/ -> publish-content/ -> skills/ -> .claude/ -> racine
CONTENT_DIR = ROOT / "rag_data" / "content" / "work"
PUBLISHED_DIR = ROOT / "rag_data" / "content" / "published"
INDEX = ROOT / "rag_data" / "content" / "INDEX.md"


def article_modifie(slug: str) -> bool:
    chemin = CONTENT_DIR / slug / "modification.json"
    return chemin.exists() and json.loads(chemin.read_text(encoding="utf-8")).get("modifie") is True


def article_optimise(slug: str) -> bool:
    chemin = CONTENT_DIR / slug / "optimisation.json"
    return chemin.exists() and json.loads(chemin.read_text(encoding="utf-8")).get("optimise") is True


def publie_index_non() -> set[str]:
    """Slugs dont la colonne « Article publié » vaut Non dans rag_data/content/INDEX.md."""
    non = set()
    for ligne in INDEX.read_text(encoding="utf-8").splitlines():
        if not ligne.startswith("| 20"):
            continue
        cases = [c.strip() for c in ligne.strip().strip("|").split("|")]
        if len(cases) >= 6 and cases[-1] == "Non":
            non.add(cases[1].strip("`"))
    return non


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    if len(sys.argv) != 1:
        print("Usage: python Etape0_lister_a_publier.py")
        sys.exit(2)

    # Les critères affichés ici reflètent la boucle de sélection ci-dessous :
    # si elle change, cette liste doit être mise à jour.
    print("**Critères de sélection** (un contenu doit remplir les trois pour être publiable) :")
    print("- son dossier est dans `rag_data/content/work/` et contient un `article.md` ;")
    print("- il a été modifié (`modification.json` avec `\"modifie\": true`) **et** optimisé "
          "(`optimisation.json` avec `\"optimise\": true`) ;")
    print("- sa colonne « Article publié » vaut `Non` dans `rag_data/content/INDEX.md`.")
    print("\nLa liste montre tous les articles non publiés ; seuls les `publiable` peuvent être publiés.")
    # Rappel des effets de la publication : à tenir à jour avec publish_to_wordpress.py.
    print("\n**Après publication d'un article** :")
    print("- l'article est créé en brouillon sur WordPress, avec ses images ;")
    print("- la trace `rag_data/content/published/<slug>.json` est écrite ;")
    print("- « Article publié » passe à `Oui` dans `rag_data/content/INDEX.md` : l'article sort de cette liste.\n")

    non_publies_index = publie_index_non()
    entrees = []
    nb_publiables = 0
    for p in sorted(CONTENT_DIR.iterdir()):
        if not (p.is_dir() and (p / "article.md").exists() and p.name in non_publies_index):
            continue
        # Détail par article : les deux conditions sont toujours affichées (modifié / non modifié,
        # optimisé / non optimisé), pour voir d'un coup d'œil ce qui manque.
        modifie, optimise = article_modifie(p.name), article_optimise(p.name)
        detail = f"{'modifié' if modifie else 'non modifié'}, {'optimisé' if optimise else 'non optimisé'}"
        if modifie and optimise:
            entrees.append((p.name, f"publiable : {detail}"))
            nb_publiables += 1
        else:
            entrees.append((p.name, f"non publiable : {detail}"))

    print(f"NB_A_PUBLIER: {nb_publiables}")
    for n, (slug, etat) in enumerate(entrees, 1):
        print(f"{n}. {slug} ({etat})")


if __name__ == "__main__":
    main()
