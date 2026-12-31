## À quoi il sert

Un moteur est le programme qui charge un modèle et calcule ses réponses. Strata est gratuit et libre, pour Windows, Linux et Mac. Il s'utilise avec sa propre application, ou comme serveur pour d'autres outils.

Nous l'avons essayé avec [Qwen4](test:qwen4-35b-a3b), un modèle trop gros pour nos 12 Go de VRAM. Tous les moteurs ont reçu les mêmes fichiers et les mêmes demandes.

## Ce qu'on a vu

- **Réponses courtes** : 192,6 tokens par seconde en moyenne, contre 90,4 avec llama.cpp seul. Un second passage a donné 193,4.
- **llama.cpp bien réglé** remonte à 111,1 tokens par seconde. L'option s'appelle MTP : le modèle propose plusieurs mots d'avance, puis les vérifie.
- **Longs documents** : après 85 000 tokens, Strata écrit encore à 167,9 tokens par seconde, contre 82,4 pour llama.cpp seul. Il a retrouvé la clé cachée.
- **Qualité** : 6 exercices de code et de logique réussis sur 6.

## Les pièges

- **Il lui faut de la RAM.** Au plus bas, il restait 9,3 Go libres sur notre PC de 32 Go, contre 12,3 Go avec llama.cpp.
- **Le premier lancement est long.** Il télécharge environ 1,4 Go en plus du modèle, puis prépare les fichiers.
- **Nous l'avions d'abord mal noté.** Notre script comptait trois échecs en code, car il exécutait le mauvais morceau des réponses ou coupait leur résultat. En relisant, elles étaient justes.

## Limites du test

- Un seul modèle, une seule machine, un seul réglage par moteur.
- Huit réponses courtes par moteur, quatre pour llama.cpp seul.
- Ces vitesses dépendent du texte demandé : du code va plus vite qu'une histoire. C'est aussi pourquoi Betelgeuse est à 103,5 ici et à 146,8 dans notre fiche Qwen4, mesurée sur une seule réponse.
