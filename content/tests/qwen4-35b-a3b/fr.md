## À quoi il sert

Il convient quand la vitesse compte : longues analyses, brouillons, code. Ses fichiers pèsent 26,8 Go, mais seuls 3 milliards de paramètres sur 35 travaillent à chaque mot, et ses grandes tables de vocabulaire restent en RAM.

## Ce qu'on a vu

- Le moteur change tout. Betelgeuse, avec un petit modèle qui devine les mots suivants (DFlash2), atteint 147 jetons par seconde. Avec llama.cpp, le même fichier donne 89.
- L'écart se réduit sur les longs textes : 84 jetons par seconde à 30 000 jetons, 79 à 91 000.
- À 91 000 jetons, il a trouvé la clé cachée pendant sa réflexion, puis ne l'a pas donnée dans sa réponse. Nous ne comptons pas ce test comme réussi.

## Les pièges

- La LoRA uncensored divise la vitesse par deux, alors que le modèle d'origine n'a refusé aucune de nos 4 demandes. Elle n'a rien apporté ici.
- Il est bavard : sa page web a été coupée à 12 000 jetons.
- Le labo de ce repo ne sait lancer que llama.cpp. Pour retrouver les 147 jetons par seconde, il faut installer Betelgeuse à part.

## Limites du test

Une seule machine. Le chiffre de 147 vient d'une réponse courte. Sur d'autres demandes, avec Betelgeuse, nous avons mesuré entre 98 et 152. Une version plus récente du moteur est sortie depuis.
