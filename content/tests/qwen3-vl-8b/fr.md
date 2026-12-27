## À quoi il sert

Il lit des images : captures d'écran, schémas, documents scannés. Nous l'utilisons pour relire des interfaces sans envoyer les captures en ligne.

## Ce qu'on a vu

- Il écrit à 68 tokens par seconde sur une réponse courte.
- Il retrouve une clé cachée dans un document de 17 000 tokens.
- D'après nos notes de labo, il traite une image de 1452 × 470 pixels en 0,94 seconde.

## Les pièges

- Sa mémoire grimpe vite avec la longueur du texte. À 24 000 tokens de contexte, 10 Go sont déjà pris.
- Pour comparer deux images, collez-les côte à côte dans un seul fichier. Envoyées séparément, il peut les traiter comme une vidéo.

## Limites du test

Nous avons mesuré la vitesse et le rappel, pas la justesse de ses descriptions d'images. Ce test reste à faire.
