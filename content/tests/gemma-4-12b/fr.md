## À quoi il sert

Pour discuter, écrire, résumer et corriger. Il tient en entier sur une carte de 12 Go, avec de la place pour de longs documents. Sur une carte de 8 Go, c'est plus juste : il occupait un peu plus de 7 Go chez nous avec 16 000 tokens de contexte.

## Ce qu'on a vu

- Il écrit à 58 tokens par seconde, et ralentit peu sur les longs textes : 44 après un document de 56 000 tokens, où il retrouve la clé cachée.
- Son français est bon, dans un mail comme dans une explication pour un enfant. Son résumé d'une réunion est clair, mais déforme un détail : Lucie devait donner une réponse avant le 10 avril, pas obtenir les autorisations.
- Interrogé trois fois sur un roman que nous avons inventé, il répond trois fois qu'il n'en trouve aucune trace.
- Calcul d'horaires et accords des participes : justes trois fois sur trois.
- Les deux fonctions Python demandées passent leurs tests.

## Les pièges

- Il réfléchit longtemps, même quand ce n'est pas utile. « Cinq repas, quatre mots chacun » lui prend de 42 à 66 secondes. Sans réflexion, il réussit aussi trois fois sur trois, en une seconde.
- Il peut réfléchir jusqu'à sa limite sans rien répondre. C'est arrivé sur une petite énigme et sur une demande de monologue, avec plus de 4 000 tokens disponibles.
- Pour un simple mail, il propose trois versions. Précisez que vous n'en voulez qu'une.

## Limites du test

Une seule machine. Trois réponses par question au plus, relues par nos soins. Le tableau des refus compte trois questions : à la quatrième, il n'a pas répondu. Nous n'avons testé ni les images ni le son.
