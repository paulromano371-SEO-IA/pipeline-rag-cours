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
"""Étape 2b de /optimize-content : phase de présentation (appel claude, par unité qui a des paragraphes à mettre en forme).

Usage : etape2b_presentation.py <slug> [--force]
Un paragraphe est mis en forme seulement s'il porte :
- un problème de présentation relevé à l'étape 1 (analyse.json), ou
- un signalement du rejugement à l'étape 2d (rejugement/<unité>.json).
Le modèle ne fait que de la mise en forme : gras, petits titres (8 mots maximum), listes à puces, découpage.
Contrôles du script : aucun mot changé, jetons et commentaires <!--src:...--> intacts, aucun encadré « À retenir » créé.
Une unité sans paragraphe ciblé est reprise telle quelle, sans appel.
Sortie : travail_optimisation/presentation/<unité>.md
Une unité déjà mise en forme est réutilisée (relancer avec --force pour la refaire).
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
_sys.path.insert(0, str(_Path(__file__).resolve().parent / "lib"))

import json
import re
import sys

from commun import appel, dossier_travail, lancer_etape, load_prompt, pop_force, sauvegarder_article, statut, texte_source
from paragraphes import TITRE_AJOUTE, correspondances, mots, norme, paragraphes, paragraphes_tagues
from sections import JETON, SRC, proteger, restaurer, separer_frontmatter, unites

# Nombre de refus « paragraphe resté identique » tolérés pour une unité. Au-delà, le paragraphe est laissé
# tel quel et signalé à l'écran : son texte d'origine n'est pas modifié, donc l'intégrité reste intacte.
LIMITE_IDENTIQUE = 3


def verifier(sortie: str, originaux: dict, est_section: bool, src_orig: list[str], mots_entree: list[str],
             lignes_entree: set[str], nb_retenir: int) -> None:
    """Contrôles sur la sortie du modèle. Lève ValueError au premier écart (le motif est renvoyé au modèle)."""
    if not sortie.strip():
        raise ValueError("unité vide : renvoie l'unité complète, mise en forme")
    if sorted(JETON.findall(sortie)) != sorted(originaux):
        raise ValueError(f"chaque jeton doit apparaître exactement une fois : attendus {sorted(originaux)}")
    # Ne contrôle que les vrais jetons ([[BLOC_n]] / [[IMG_n]]) : un « [[ » ordinaire (notation matricielle) est du texte.
    for ligne in sortie.split("\n"):
        if JETON.search(ligne) and ligne.strip() not in originaux:
            raise ValueError("un jeton doit être seul sur sa ligne, sans autre texte")
    if "```" in sortie:
        raise ValueError("n'écris aucun bloc de code : les blocs sont déjà protégés par leurs jetons")
    titres = [l for l in sortie.split("\n") if l.startswith("## ")]
    if est_section:
        if len(titres) != 1 or not sortie.startswith("## "):
            raise ValueError("la section doit commencer par un seul titre H2 (« ## ») en première ligne")
    elif titres:
        raise ValueError("le préambule ne doit contenir aucun titre H2")
    # Ensemble des sources identique : aucune source ajoutée, aucune source perdue.
    # Le nombre d'occurrences de chaque source peut varier (deux puces peuvent se fusionner).
    if set(SRC.findall(sortie)) != set(src_orig):
        raise ValueError("les commentaires <!--src:...--> doivent rester les mêmes : aucune source ajoutée ni perdue")

    # Les mots peuvent être réécrits dans les paragraphes ciblés (le contrôle « mots identiques » est retiré).
    # Seule limite conservée : un petit titre ajouté fait 8 mots maximum.
    for ligne in sortie.split("\n"):
        if TITRE_AJOUTE.match(ligne) and ligne.strip() not in lignes_entree and len(mots(ligne)) > 8:
            raise ValueError(f"petit titre ajouté trop long (8 mots maximum) : « {ligne.strip()} »")
    if sortie.lower().count("retenir") != nb_retenir:
        raise ValueError("n'ajoute ni ne retire aucun encadré « À retenir »")


def main() -> int:
    force = pop_force()
    if len(sys.argv) != 2:
        print("usage : etape2b_presentation.py <slug> [--force]", file=sys.stderr)
        return 2
    slug = sys.argv[1].strip()
    sauvegarder_article(slug)

    dossier = dossier_travail(slug)
    analyse_path = dossier / "analyse.json"
    if not analyse_path.exists():
        lancer_etape("etape1_analyse.py", slug)
    dossier_reec = dossier / "reecriture"
    _, corps = separer_frontmatter(texte_source(slug))
    liste_unites = unites(corps)
    if any(not (dossier_reec / f"{u['id']}.md").exists() for u in liste_unites):
        lancer_etape("etape2_reecriture.py", slug)
    if any(not (dossier / "rejugement" / f"{u['id']}.json").exists() for u in liste_unites):
        lancer_etape("etape2d_rejugement.py", slug)  # rejugement manquant : étapes 2c et 2d relancées automatiquement
    if any(not (dossier / "mesure" / f"{u['id']}.json").exists() for u in liste_unites):
        lancer_etape("etape2c_mesure.py", slug)  # ajout : mesures manquantes (dont le signalement paragraphe_lourd) relancées

    analyse = json.loads(analyse_path.read_text(encoding="utf-8"))
    dossier_pres = dossier / "presentation"
    dossier_pres.mkdir(parents=True, exist_ok=True)
    system = (load_prompt("etape2b_presentation.md")
              + "\n\n# Article complet (contexte)\n\n" + texte_source(slug))

    modifiees = 0
    for unite in liste_unites:
        identifiant = unite["id"]
        fichier = dossier_pres / f"{identifiant}.md"
        if fichier.exists() and not force:
            print(f"  [présentation] {identifiant} : déjà faite (--force pour la refaire)")
            continue

        contenu = (dossier_reec / f"{identifiant}.md").read_text(encoding="utf-8")
        prefixe = contenu[: len(contenu) - len(contenu.lstrip("\n"))]
        suffixe = contenu[len(contenu.rstrip("\n")):]
        protege, originaux = proteger(contenu.split("\n"))
        texte_protege = protege.strip("\n")

        # Paragraphes ciblés : ceux de l'étape 1 (retrouvés dans l'original) et ceux signalés au rejugement.
        anciens = paragraphes(proteger(unite["lignes"])[0])
        nouveaux = paragraphes(protege)
        correspondance = correspondances(anciens, nouveaux)
        tagues, non_trouves = paragraphes_tagues(anciens, analyse.get(identifiant, {}).get("problemes", []))
        for extrait in non_trouves:
            print(f"  [présentation] {identifiant} : extrait non retrouvé, paragraphe non traité : « {extrait} »",
                  file=sys.stderr)
        cibles: dict[int, list[dict]] = {}
        for j, origine in enumerate(correspondance):
            if origine in tagues:
                cibles.setdefault(j, []).extend(tagues[origine])
        rejuges = json.loads((dossier / "rejugement" / f"{identifiant}.json").read_text(encoding="utf-8"))
        for r in rejuges["paragraphes"]:
            cibles.setdefault(r["index"], []).append(r)
        # Ajout : paragraphes lourds signalés par le script à l'étape 2c (règle paragraphe_lourd).
        mesure = json.loads((dossier / "mesure" / f"{identifiant}.json").read_text(encoding="utf-8"))
        for it in mesure["paragraphes"]:
            if it.get("lourd") and not any(m["categorie"] == "paragraphe_lourd" for m in cibles.get(it["index"], [])):
                cibles.setdefault(it["index"], []).append(
                    {"categorie": "paragraphe_lourd", "explication": "plus de 4 phrases ou plus de 4 lignes à l'écran (mesuré par le script)"})

        if not cibles:
            fichier.write_text(contenu, encoding="utf-8")
            print(f"  [présentation] {identifiant} : aucun paragraphe à mettre en forme, reprise telle quelle")
            continue

        liste = "\n\n".join(
            f"[P{j + 1}] problème : " + " ; ".join(f"{m['categorie']} ({m['explication']})" for m in cibles[j])
            + f"\n{nouveaux[j]}"
            for j in sorted(cibles))
        libelle = f"section H2 « {unite['titre']} »" if unite["titre"] else "préambule"
        user = (f"Unité à mettre en forme : {libelle}\n\n"
                f"Paragraphes à mettre en forme (les autres restent identiques) :\n\n{liste}\n\n"
                f"Unité complète (jetons à l'identique) :\n\n{texte_protege}")

        mots_entree = mots(texte_protege)
        lignes_entree = {l.strip() for l in texte_protege.split("\n")}
        src_orig = sorted(SRC.findall(protege))
        nb_retenir = texte_protege.lower().count("retenir")
        est_section = bool(unite["titre"])
        # Ajout : texte normalisé de chaque paragraphe signalé, pour vérifier qu'il a bien été modifié.
        signales = {j: norme(nouveaux[j]) for j in cibles if j < len(nouveaux)}

        compteur = {"identique": 0}  # refus « resté identique » pour cette unité
        laisses: list[int] = []  # paragraphes laissés tels quels après LIMITE_IDENTIQUE refus

        def parse(raw: str, originaux=originaux, est_section=est_section, src_orig=src_orig,
                  mots_entree=mots_entree, lignes_entree=lignes_entree, nb_retenir=nb_retenir,
                  prefixe=prefixe, suffixe=suffixe, signales=signales) -> str:
            m = re.search(r"<unite>\n?(.*?)\n?</unite>", raw, re.S)
            if not m:
                raise ValueError("balise <unite> absente : réponds uniquement avec le bloc <unite>")
            sortie = m.group(1).strip("\n")
            verifier(sortie, originaux, est_section, src_orig, mots_entree, lignes_entree, nb_retenir)
            # Ajout : un paragraphe signalé ne doit pas revenir identique (un simple titre ajouté ne suffit pas).
            restes = {norme(p) for p in paragraphes(sortie)}
            identiques = [j for j, texte_norme in signales.items() if texte_norme in restes]
            if identiques:
                compteur["identique"] += 1
                if compteur["identique"] < LIMITE_IDENTIQUE:
                    j = identiques[0]
                    raise ValueError(f"le paragraphe [P{j + 1}] signalé est resté identique : mets-le en forme "
                                     "(découpage, liste à puces, gras) pour répondre au problème signalé")
                # Limite atteinte : la réponse est acceptée, le ou les paragraphes restent tels quels.
                laisses.extend(j + 1 for j in identiques if j + 1 not in laisses)
            return prefixe + restaurer(sortie, originaux) + suffixe

        nouveau = appel(slug, "2b", system, user, parse)
        if laisses:
            noms = ", ".join(f"P{n}" for n in laisses)
            print(f"  [présentation] {identifiant} : {noms} non mis en forme après {LIMITE_IDENTIQUE} refus, "
                  "laissé(s) tel(s) quel(s)")
        fichier.write_text(nouveau, encoding="utf-8")
        modifiees += 1
        print(f"  [présentation] {identifiant} : {len(cibles)} paragraphe(s) mis en forme")

    statut("2b", True, f"{modifiees} unité(s) mise(s) en forme, les autres reprises telles quelles")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
