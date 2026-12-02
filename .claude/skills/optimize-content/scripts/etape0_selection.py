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
"""Étape 0 de /optimize-content : liste des articles optimisables, ou résolution d'un numéro en slug.

Usage : etape0_selection.py [--modifies|--non-modifies] [<slug>|<numéro>]
Sans argument ni drapeau : affiche seulement les critères de sélection. Avec --modifies ou --non-modifies : liste numérotée des articles modifiés par /modify-content (ou, avec --non-modifies,
des articles non modifiés) qui ne sont pas totalement optimisés (optimisation.json absent ou « optimise » différent
de true), avec leur statut de publication (« publié » ou « jamais publié »). Aucune modification.
Un numéro désigne un article de la liste choisie (modifiés par défaut, non modifiés avec --non-modifies).
Avec un <slug> déjà optimisé (optimisation.json présent) : remise à zéro avant une nouvelle optimisation.
Supprime optimisation.json, optimisation.md et travail_optimisation/, restaure article.md depuis
sauvegarde_avant_optimisation/article.md, puis supprime sauvegarde_avant_optimisation/.
La restauration est vérifiée avant toute suppression : sans sauvegarde, rien n'est supprimé.
Codes de sortie : 0 OK, 2 échec.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import shutil
import sys

from commun import (SAUVEGARDE, article_modifie_par_modify, article_optimise, article_totalement_optimise,
                    contenus_disponibles, dossier_contenu, dossier_travail, nettoyer_execution_incomplete, statut,
                    statut_publication, titre_article)


def remise_a_zero(slug: str) -> bool:
    """Relance sur un article déjà optimisé. Renvoie False, sans rien supprimer, si la sauvegarde manque."""
    dossier = dossier_contenu(slug)
    sauvegarde = dossier / SAUVEGARDE / "article.md"
    if not sauvegarde.exists():
        statut("0", False, f"`{slug}` : sauvegarde introuvable ({sauvegarde}), remise à zéro annulée, rien supprimé")
        return False
    # 1. Restauration de article.md depuis la sauvegarde (faite avant toute suppression).
    (dossier / "article.md").write_bytes(sauvegarde.read_bytes())
    # 2. Suppression du travail de l'optimisation précédente.
    for fichier in (dossier / "optimisation.json", dossier / "optimisation.md"):
        if fichier.exists():
            fichier.unlink()
    if dossier_travail(slug).exists():
        shutil.rmtree(dossier_travail(slug))
    # 3. Suppression de la sauvegarde, désormais inutile puisque article.md est restauré.
    shutil.rmtree(dossier / SAUVEGARDE)
    print(f"  [remise à zéro] `{slug}` : article.md restauré, optimisation précédente supprimée")
    return True


def contenus_modifies() -> list[str]:
    """Articles modifiés par /modify-content qui ne sont pas totalement optimisés."""
    return [slug for slug in contenus_disponibles()
            if article_modifie_par_modify(slug) and not article_totalement_optimise(slug)]


def contenus_non_modifies() -> list[str]:
    """Articles non modifiés par /modify-content (pas de modification.json, ou « modifie » différent de true)
    qui ne sont pas totalement optimisés."""
    return [slug for slug in contenus_disponibles()
            if not article_modifie_par_modify(slug) and not article_totalement_optimise(slug)]


def afficher_criteres() -> None:
    # Les critères affichés ici reflètent contenus_modifies(), contenus_non_modifies() et statut_publication() :
    # si l'un d'eux change, ce texte doit être mis à jour.
    print("**Critères de sélection** (un contenu doit remplir les trois) :")
    print("- son dossier est dans `rag_data/content/work/` et contient un `article.md` (publié ou non) ;")
    print("- `modification.json` avec `\"modifie\": true` le classe « modifié », son absence « non modifié » ;")
    print("- il n'est pas totalement optimisé (`optimisation.json` avec `\"optimise\": true` l'exclut des deux listes).")
    # Rappel des effets de la fin de la commande (étapes 0b, 4 et 5) : à tenir à jour avec ces étapes.
    print("\n**Après optimisation d'un article** :")
    print("- `article.md` est réécrit (sauvegarde conservée dans `sauvegarde_avant_optimisation/`) ;")
    print("- `optimisation.json` est créé : l'article sort de cette liste ;")
    print("- « Article publié » passe à Non dans `INDEX.md` ;")
    print("- la trace de publication est supprimée : à republier avec `/publish-content`.")


def lister(non_modifies: bool) -> None:
    slugs = contenus_non_modifies() if non_modifies else contenus_modifies()
    for numero, slug in enumerate(slugs, 1):
        print(f"{numero:>3}. `{slug}` — {statut_publication(slug)}")
    libelle = "non modifié(s)" if non_modifies else "modifié(s)"
    print(f"\n{len(slugs)} contenu(s) {libelle}")


def main() -> int:
    # Liste des mots tapés après le nom du script (le premier mot, le nom du script, est exclu).
    arguments = sys.argv[1:]
    # Vrai si le drapeau --non-modifies est présent dans les arguments.
    non_modifies = "--non-modifies" in arguments
    # Si le drapeau est là, on le retire pour ne garder que le slug ou le numéro.
    if non_modifies:
        arguments.remove("--non-modifies")
    # Drapeau --modifies : liste des articles modifiés (le défaut avant l'ajout des critères).
    modifies = "--modifies" in arguments
    if modifies:
        arguments.remove("--modifies")
    # Aucun argument restant : sans drapeau, on affiche seulement les critères (avant la question du SKILL) ;
    # avec --modifies ou --non-modifies, on affiche la liste choisie. Sortie avec le code 0 (OK).
    if not arguments:
        if modifies or non_modifies:
            lister(non_modifies)
        else:
            afficher_criteres()
        return 0
    # Plus d'un argument restant : on affiche le message d'usage et on sort avec le code 2 (échec).
    if len(arguments) != 1:
        print("usage : etape0_selection.py [--modifies|--non-modifies] [<slug>|<numéro>]", file=sys.stderr)
        return 2
    # Le seul argument restant, sans espaces au début ni à la fin.
    argument = arguments[0].strip()
    # Cas numéro : l'argument ne contient que des chiffres.
    if argument.isdigit():
        # On construit la liste correspondant au choix (non modifiés ou modifiés).
        slugs = contenus_non_modifies() if non_modifies else contenus_modifies()
        # Conversion du texte tapé en nombre entier.
        numero = int(argument)
        # Si le numéro n'est pas entre 1 et la taille de la liste, erreur et sortie avec le code 2.
        if not 1 <= numero <= len(slugs):
            statut("0", False, f"numéro {numero} hors liste (1 à {len(slugs)})")
            return 2
        # On retire 1 : l'affichage commence à 1, la liste Python commence à 0.
        slug = slugs[numero - 1]
    # Cas slug : l'argument est pris tel quel comme nom d'article.
    else:
        slug = argument
        # Si le dossier de l'article ou son article.md n'existe pas, erreur et sortie avec le code 2.
        if not (dossier_contenu(slug) / "article.md").exists():
            statut("0", False, f"aucun article `{slug}` dans rag_data/content/work/")
            return 2
        # Si l'article a déjà été optimisé, on le remet à zéro ; si la remise à zéro échoue, sortie avec le code 2.
        if article_optimise(slug) and not remise_a_zero(slug):
            return 2
    # Suppression des restes d'une exécution précédente restée incomplète pour cet article.
    nettoyer_execution_incomplete(slug)
    # Affiche « OK » avec le slug, le titre de l'article et son statut de publication.
    statut("0", True, f"contenu `{slug}` sélectionné ({titre_article(slug)}, {statut_publication(slug)})")
    # Sortie normale de la fonction avec le code 0 (OK).
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
