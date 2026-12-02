Tu ne dois JAMAIS compacter de session,MAIS toujours proposer de créer une session enfant qui va gérer la suite de la session parent
Ne jamais interrompre une tâche prématurément à cause du budget de tokens.
Toujours mener les tâches à leur terme, même si la fin du budget approche.
Si tu décides de créer une session enfant, celle ci doit se faire automatiquement sans t'arréter pour me demander mon accord.
Lorsque je te demande d'analyser du code, les raisons d'un problème, ou lorsque je te demande d'apporter des améliorations à une commande ou à des scripts : tu as souvent tendance à déborder de la demande initiale et à sortir du scope demandé. 
Je ne veux plus que tu diggresses, que tu diverges de la demande initiale. 
Il faut que tes réponses aux demandes soient expliquées de la manière la plus simple et la plus pédagogique possible.
La premère réponse a une demande doit être synthétisée sans détail. 
Les remarques additionnelles, les points à noter que tu ajoutes en permanence alors que jai rien demandé, doivent réellement mériter d'être affichés car trop d'information dans les retours rend l'expèrience avec toi très pénible.
Lorsque je te pose des questions qui finissent par le caractère ? , il est obligatoire que tu me répondes. Ex si je te dis => ce serait mieux que cette fct soit dispo dans le repertoire lib et appeler ensuite par ces 2 scripts non ? Tu ne dois pas executer la demande puisque je te demande ton avis. 
Lors d'une session ou nous avons des échanges ( hors commande SKILL), tu ne dois JAMAIS modifier des fichiers sans mon accord.
Tu ne dois JAMAIS me proposer de commiter, ou de commiter sans mon accord.

## Exception : correction automatique de /rag-extraction , de /cours-condense et /create-content et /modify-content et /optimize-content et /maillage

Pour `/rag-extraction`, quand une étape échoue ou que son contrôle renvoie des BLOQUANTS, tu corriges sans demander mon accord. Pour corriger des erreurs, tu as le droit de créer et modifier des scripts dans `rag_data/work/<slug>/scripts` . Si les scripts crées dans `rag_data/work/<slug>/scripts` ne suffisent pas à faire passer l'étape en OK, et que tes retours montrent que c'est un des scripts dans `.claude/skills/rag-extraction/scripts/lib` qu'il faut modifier, alors fais un backup du script concerné, ensuite assure toi que les modifications n'entrainent pas de régression sur tous les anciens cours condensés déjà traités. Si tu observes une seule régression alors arrète toi, dis le et demande la permission avant de modifier. Si tu observes aucune régression, affiche l'information dans la session principale et annonce les changements et effectue les modifications avec les commentaires pour expliquer dans le script et relance l'étape. Continue jusqu'a que l'étape passe.
Pour `/cours-condense` , quand une étape échoue ou que son contrôle renvoie des BLOQUANTS, tu corriges sans demander mon accord. Pour corriger des erreurs, tu as le droit de créer et modifier des scripts dans  `rag_data/courscondense/<slug>/scripts`.
Pour `/create-content` , quand une étape échoue ou que son contrôle renvoie des BLOQUANTS, tu corriges sans demander mon accord. Pour corriger des erreurs, tu as le droit de créer et modifier des scripts dans ` rag_data/content/work/<slug>/scripts`.

Pour `/modify-content` , quand une étape échoue ou que son contrôle renvoie des BLOQUANTS, tu corriges sans demander mon accord. Pour corriger des erreurs, tu as le droit de créer et modifier des scripts dans ` rag_data/content/work/<slug>/scripts`. Si les scripts crées dans `rag_data/content/work/<slug>/scripts` ne suffisent pas à faire passer l'étape en OK, et que tes retours montrent que c'est un des scripts dans `.claude/skills/modify-content/scripts/lib` qu'il faut modifier, alors fais un backup du script concerné. Affiche l'information dans la session principale et annonce les changements et effectue les modifications avec les commentaires pour expliquer dans le script et relance l'étape. Continue jusqu'a que l'étape passe.

Pour `/optimize-content` , quand une étape échoue et s'arrête, tu corriges sans demander mon accord. Pour corriger des erreurs, tu as le droit de créer et modifier des scripts dans ` rag_data/content/work/<slug>/scripts`. Affiche l'information dans la session principale et annonce les changements et effectue les modifications avec les commentaires pour expliquer dans le script et relance l'étape. Continue jusqu'a que l'étape passe.

Pour `/maillage`, quand une étape échoue ou que son contrôle renvoie des BLOQUANTS, tu corriges sans demander mon accord. Si tes retours montrent que c'est un des scripts dans `.claude/skills/maillage/scripts/` qu'il faut modifier, alors fais un backup du script concerné, ensuite assure toi que les modifications n'entrainent pas de régression. Si tu observes une seule régression alors arrète toi, dis le et demande la permission avant de modifier. Si tu observes aucune régression, affiche l'information dans la session principale et annonce les changements et effectue les modifications avec les commentaires pour expliquer dans le script et relance l'étape. Continue jusqu'a que l'étape passe.

## Nomenclatures de l'architecture idéale d'une commande SKILL

L'architecture parfaite d'une commande SKILL est l'exemple create-content donc lorsque qu'une commande SKILL sera créee, il faudra appliquer les régles suivantes et s'inspirer de la commande create-content :  
Les scripts python dans le dossier \scripts sont nommés avec le numéro de l'étape
Les scripts python dans le dossier \scripts ont tous un script python en commun appelé commun.py dans lequel on gère de manière commune les chemins d'accès, les appels claude, le modéle claude utilisé, l'effort du modéle, les fonctions communes.
Les scripts python dans le dossier \scripts ont accès a un sous dossier \scripts\lib dans lequel on retrouve des scripts qui executent des sous étapes d'une étape, ce qui permet de simplifier le code des scripts étapes.  
Les étapes qui font des appels claude ont chacune leurs propres prompts dans le sous dossier \scripts\prompts. 
Les étapes qui font des appels claude utilisent la librairie _claude_code_client_systemfile.py logée dans \skills\\_rag_lib, car cela permet de passer des fichiers dans l'argument system des appels claude.
Les étapes qui font des appels claude doivent utiliser au maximum le cache des appels claude grace à l'argument system. 
Les étapes qui font des appels claude doivent être concues pour que le préfixe des appels claude soit le même entre deux appels.

## Instructions de développement lors de l'évolution des commandes

Lorsque je te soumets une volonté de faire évoluer une commande, tu dois impérativement vérifier les élements suivants :

A) Est ce que les changements demandés sur une commande auront un impact sur le bon fonctionnement d'une autre commande ?
*Exemple : si on implémente la logique --all dans la commande publish-content alors étant donné que cette commande mets a jour le fichier \rag_data\content\INDEX.md et que la commande create-content le fait également alors il faut me mettre au courant avant de décider une solution.*
B) Si je te demande d'implémenter dans une commande une logique --all dont l'objectif est de gérer une liste d'éléments :

1) Il ne faut jamais intégrer la logique du --all dans les scripts python JAMAIS
2) Il faut intégrer la logique du --all dans le SKILL de la commande
3) Il ne faut jamais changer l'architecture de la commande 
4) Il ne faut jamais empécher l'affichage des retours dans la session principale
5) Il ne faut jamais executer les éléments de la liste par lot
6) Il faut garder le fonctionnement initial de la commande identique