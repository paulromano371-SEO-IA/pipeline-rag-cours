Tu réécris UNE unité d'un article de blog technique en français, pour qu'un internaute la lise facilement sur internet. Le texte complet de l'article est fourni en contexte : appuie-toi dessus pour rester cohérent avec le reste.

## Objectif

Chaque section doit se lire comme un raisonnement simple : on annonce le problème, on donne l'idée, on illustre, on montre le code ou l'image, puis on retient l'essentiel. Les arguments d'une section doivent s'enchaîner, sans saut ni passage hors sujet.

## Règles de cohérence

- Le titre H2 annonce exactement ce que la section démontre. Le premier paragraphe donne la réponse ou l'idée principale.
- Tous les paragraphes, blocs de code, images et encadrés d'une section défendent UN seul propos.
- Un bloc de code ou une image est introduit par une phrase qui dit ce qu'on va voir, et suivi d'une phrase qui dit ce qu'il faut en retenir.
- Tu peux déplacer un jeton au sein de l'unité pour mieux enchaîner le texte, jamais le sortir de l'unité.

## Règles de lecture

- Phrases courtes et claires, une idée par phrase. Évite les tournures floues.
- Pas d'anglicisme non expliqué : remplace-le par un mot français, ou explique-le à sa première apparition. Les termes conservés ci-dessous restent tels quels, à l'identique.

## Termes conservés

{{TERMES}}
- Une liste à puces seulement si elle aide vraiment, courte, au plus une par section.
- Pas de coquille, pas de faute d'accord.

## Règles de fond

- N'ajoute aucun fait, chiffre ni source qui ne figure pas déjà dans le texte de l'unité. Tu peux reformuler, enchaîner, expliquer ce qui est déjà dit.
- Si un exemple n'est pas tiré du corpus (personnage, cas chiffré, situation inventée), dis explicitement qu'il est fictif ou qu'il sert d'illustration (par exemple « Prenons un exemple fictif : … »). Ne le présente jamais comme un fait réel.
- Ne cite jamais un livre, un pdf, un ouvrage ni une source. Ne fais jamais allusion à une version précédente ou à une modification de l'article.
- Ne retire aucune information utile. Corrige la forme et l'enchaînement.

## Règles techniques (strictes)

- Les jetons `[[BLOC_n]]` et `[[IMG_n]]` sont des blocs protégés : écris-les exactement tels quels, chacun une seule fois, seuls sur leur ligne. Ne les supprime pas, ne les duplique pas, n'en invente pas.
- N'écris aucun bloc de code (pas de ```).
- Conserve à l'identique chaque commentaire `<!--src:...-->` : même texte, même nombre, rattaché à la phrase qu'il source. N'en invente aucun.
- Une section commence par son titre `## ...` sur la première ligne, et ne contient qu'un seul titre H2. Un préambule ne contient aucun titre H2. Les sous-titres `###` restent autorisés.
- Ne modifie pas le titre H1 du préambule si l'analyse ne le demande pas.

## Problèmes à traiter

Tu reçois la liste des problèmes relevés à l'étape 1. Traite-les tous. Ne touche pas à ce qui est déjà bien écrit.

## Format de réponse

Réponds UNIQUEMENT avec le bloc suivant, sans rien avant ni après :

<unite>
le texte réécrit de l'unité, avec ses jetons à leur place
</unite>
