# /publish-content

Envoie sur WordPress un article déjà créé, modifié et optimisé, sous forme de brouillon, avec ses images.

## À quoi ça sert

- Elle crée l'article sur WordPress en brouillon : la mise en ligne finale se fait toujours à la main, dans WordPress.
- Elle envoie chaque image avec son texte alternatif, sa légende et sa description renseignés.
- Elle ajoute l'image de couverture comme image mise en avant de l'article.
- Elle conserve les formules mathématiques pour qu'elles s'affichent correctement sur le site.
- Elle ne publie que les articles déjà modifiés par `/modify-content` et optimisés par `/optimize-content`.

## Comment la lancer

| Commande | Effet |
|---|---|
| `/publish-content` | Affiche la liste numérotée des articles non encore publiés, chacun marqué « publiable » ou « non publiable » avec ce qui lui manque. Tu réponds ensuite par un numéro ou par `ALL`. |
| `/publish-content <slug>` | Prépare la publication de cet article : d'abord une simulation, puis la publication réelle après ta confirmation. |
| Réponse `ALL` | Publie tous les articles publiables de la liste, un par un, dans l'ordre affiché, sans simulation. |

Un article « non publiable » est refusé : la commande te dit s'il lui manque la modification ou l'optimisation.

## Le déroulé, étape par étape

| Étape | Ce qui se passe | Ce que ça produit |
|---|---|---|
| 0. Sélection | La commande liste les articles non publiés et indique pour chacun s'il est modifié et optimisé. | Une liste numérotée. |
| 1. Vérification WordPress | Elle regarde si l'article existe déjà sur le site. Si oui, elle ne propose que sa mise à jour, jamais un second brouillon. | Un message « déjà en ligne » ou « absent ». |
| 2. Simulation | Elle affiche, sans rien écrire sur le site, ce qui serait envoyé : texte alternatif, légende et description de chaque image, et résumé du post. | Un aperçu à relire avec toi. |
| 3. Images | Après ta confirmation, elle envoie chaque image avec ses trois champs. Une image déjà présente dans la médiathèque est réutilisée sans nouvel envoi. | Les images sur WordPress. |
| 4. Conversion | Elle convertit l'article en HTML et retire les commentaires de suivi invisibles. | Le contenu prêt pour WordPress. |
| 5. Création | Elle crée l'article en brouillon, avec son titre, son extrait, son slug et son image mise en avant. | Le brouillon sur WordPress. |
| 6. Suivi | Elle enregistre une trace de publication et passe l'article à « publié » dans l'index. | La trace locale et l'index à jour. |

## Où trouver le résultat

```
rag_data/content/
├── INDEX.md                  « Article publié » passe à Oui
├── published/<slug>.json     trace : identifiant du post, statut, lien du brouillon, date
└── work/<slug>/              article, images et image de couverture
```

Le brouillon lui-même se trouve dans WordPress, à l'adresse affichée à la fin de la commande.

## Si une étape échoue

En cas d'erreur HTTP, la commande affiche la réponse de WordPress et s'arrête, sans relancer aveuglément : le problème (identifiants, permissions, plugin manquant) est à diagnostiquer avec toi. Avec `ALL`, un échec est signalé et la commande passe à l'article suivant, puis un bilan liste les réussites et les échecs.

## À savoir

- Les légendes et descriptions des images ne mentionnent jamais les pdf sources.
- Les images sont repérées par leur nom de fichier : une image modifiée sous le même nom n'est pas renvoyée, sauf avec `--no-check-existing`.
- Les identifiants WordPress sont lus dans un fichier `.env` placé à côté du script de publication. S'il manque, la commande explique quoi renseigner.
- Relancer `ALL` ne reprend que les articles sans trace de publication.
