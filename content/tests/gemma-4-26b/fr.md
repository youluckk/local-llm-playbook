## À quoi il sert

Pour discuter, écrire, résumer et corriger. Il est plus gros que la carte graphique, mais il n'utilise qu'environ 4 milliards de ses 26 milliards de paramètres à chaque mot. Il reste donc rapide.

## Ce qu'on a vu

- Il écrit à 117 tokens par seconde, contre 58 pour Gemma 4 12B sur le même PC.
- Dans nos essais en français, ses réponses sont du même niveau que celles [du 12B](test:gemma-4-12b) : bon mail, calculs et accords justes trois fois sur trois. Son résumé déforme aussi un détail : il attribue à tous les participants une idée de Karim.
- Interrogé trois fois sur un roman que nous avons inventé, il ne l'invente jamais.
- Il retrouve une clé cachée dans un document de 28 000 tokens, le plus long que nous avons essayé.

## Les pièges

- Sa vitesse dépend du réglage. Avec le cache d'experts de llama.cpp, il atteint 117 tokens par seconde, mais garde une copie complète en RAM : 14 Go de plus. Avec le placement automatique simple, il en demande bien moins et écrit à 95 tokens par seconde.
- La première réponse à un document après le chargement est plus lente : 68 tokens par seconde au lieu d'une centaine ensuite.
- Il réfléchit longtemps pour rien : de 29 à 58 secondes pour « cinq repas, quatre mots chacun », contre une demi-seconde sans réflexion, avec le même résultat.
- Comme le 12B, il a épuisé sa limite sans répondre sur une petite énigme et sur une demande de monologue.

## Limites du test

Une seule machine, avec 32 Go de RAM. Trois réponses par question au plus, relues par nos soins. Le tableau des refus compte trois questions : à la quatrième, il n'a pas répondu. Nous n'avons pas testé les images.
