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
"""Outils du graphe de /maillage (etape1_build_index) : recherche de similarité rapide et graphe en mémoire.

- FastCosine : remplace graph_store.cosine_similarities DANS CE PROCESSUS (aucun fichier partagé modifié) :
  même résultat, mais la matrice des embeddings connus est conservée d'un appel à l'autre au lieu d'être
  reconvertie à chaque mention (sinon un passage complet était interminable).
- FakeGraph : graphe sans Kuzu pour les tours de simulation de l'arbitrage (mêmes appels que ConceptGraph).
"""
from __future__ import annotations

import numpy as np


class FastCosine:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.refs: list = []   # références gardées : évite qu'un id() soit réutilisé
        self.ids: list[int] = []
        self.M = np.zeros((0, 0))

    def __call__(self, query, candidates):
        n = len(candidates)
        if n == 0:
            return []
        k = len(self.ids)
        ids = [id(c) for c in candidates]
        if n < k or ids[:k] != self.ids:
            self.reset()
            k = 0
        if n > k:
            rows = np.asarray(candidates[k:], dtype=np.float64)
            norms = np.linalg.norm(rows, axis=1, keepdims=True)
            rows = np.divide(rows, norms, out=np.zeros_like(rows), where=norms > 0)
            self.M = rows if k == 0 else np.vstack([self.M, rows])
            self.refs.extend(candidates[k:])
            self.ids = ids
        q = np.asarray(query, dtype=np.float64)
        qn = np.linalg.norm(q)
        if qn == 0:
            return [0.0] * n
        return (self.M @ (q / qn)).tolist()


class FakeGraph:
    """Graphe en mémoire pour les tours de simulation : mêmes appels que ConceptGraph, sans Kuzu."""
    def __init__(self) -> None:
        self.n = 0

    def create_concept(self, canonical_form, type_, alias, embedding, sense=""):
        self.n += 1
        return f"sim{self.n}"

    def add_alias(self, concept_id, alias) -> None:
        pass

    def add_chunk(self, *args) -> None:
        pass

    def link_mention(self, *args) -> None:
        pass
