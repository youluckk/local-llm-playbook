## À quoi il sert

C'est le modèle à choisir pour un texte créatif ou une page web, quand on préfère attendre un peu et corriger moins. C'est aussi le seul grand modèle de notre sélection qui tient entièrement sur la carte graphique.

## Ce qu'on a vu

- Sa page web était complète et suivait la consigne dès la première tentative.
- La vitesse est stable : 39 tokens par seconde sur une réponse courte, 33 avec 47 000 tokens.
- La LoRA uncensored pèse 8,6 Mo et coûte environ 1 token par seconde. Elle a levé le seul refus que nous avons observé, sur le crochetage d'une serrure d'entraînement.

## Deux compressions comparées

L'institut ISTA propose une autre compression du même modèle, GSQ-RCO IQ2_S. Nous l'avons comparée à la nôtre, avec les mêmes questions.

- **Plus rapide** : 45 tokens par seconde, contre 40,1. Elle prend aussi moins de place sur la carte, 9,6 Go contre 10,7.
- **Même niveau** : 41 exercices réussis sur 50, contre 40. Un écart d'un point ne veut rien dire.
- **Notre choix** : la nouvelle, pour la vitesse. Si vous avez déjà l'ancienne, rien ne presse.

## Les pièges

- **Il réfléchit longtemps.** Avec 4 000 tokens au plus par réponse, 9 réponses sur 50 sont coupées avant la fin. Même avec 16 000, il en reste 4 sur 20 sur les exercices difficiles. Voir [l'examen commun](test:examen-commun).
- La carte travaille plus : environ 218 W et 75 °C, contre environ 160 W pour Nemotron.
- Nos anciennes notes donnaient son phare en 3D pour réussi. À l'écran, il n'y a pas de phare. Voir [le test complet](test:one-shot-vs-agent).

## Limites du test

Une seule machine. La qualité « créative » est un jugement humain sur une page, pas une mesure.
