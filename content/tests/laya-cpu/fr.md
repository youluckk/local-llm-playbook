## À quoi il sert

Laya n'écrit pas. On lui donne un message et des questions fermées, il renvoie une catégorie et un score. Cela permet par exemple de choisir quel modèle doit répondre, ou de repérer une tentative d'injection, sans toucher à la carte graphique.

## Ce qu'on a vu

- Le temps dépend de la longueur du message et des questions : 48 millisecondes pour un choix simple, 137 à 162 pour un tri réaliste avec deux questions.
- Sur 4 demandes à orienter, 3 sont bien classées. « Rappelle-moi la commande git pour voir les 5 derniers commits » part à tort vers l'agent de code.
- Notre exemple d'injection obtient un score de 0,99. Une demande de code normale obtient déjà 0,37 : le seuil d'alerte doit donc être haut.

## Les pièges

Nos premières notes annonçaient 35 à 49 millisecondes. C'est vrai pour une question courte, pas pour un usage réel.

## Limites du test

Cinq messages, répétés 20 fois chacun pour le temps de réponse. C'est assez pour mesurer la vitesse, pas pour juger la fiabilité.
