## À quoi il sert

Un moteur est le programme qui charge un modèle et calcule ses réponses. Strata est gratuit et libre, pour Windows, Linux et Mac. Il s'utilise avec sa propre application, ou comme serveur pour d'autres outils.

Nous l'avons comparé à trois autres réglages avec [Qwen4](test:qwen4-35b-a3b), un modèle trop gros pour nos 12 Go de VRAM. Tous ont reçu les mêmes fichiers et les mêmes demandes.

## Ce qu'on a vu

- **Réponses courtes** : 206,1 tokens par seconde, contre 90,9 avec llama.cpp seul. Du code monte à 234,7, une histoire descend à 164,7.
- **llama.cpp bien réglé** remonte à 114,8 tokens par seconde. L'option s'appelle MTP : le modèle propose plusieurs mots d'avance, puis les vérifie.
- **Longs documents** : après 90 000 tokens, Strata écrit encore à 181 tokens par seconde, contre 84,2 pour llama.cpp seul. Tous ont retrouvé la clé cachée à chaque essai.
- **Électricité** : la carte dépense 0,95 joule par token, contre 1,72 avec llama.cpp seul. Elle travaille moins longtemps.
- **Qualité** : sur 50 exercices, 41 réussis avec Strata, 43 avec Betelgeuse, 43 avec llama.cpp et MTP, 39 avec llama.cpp seul. Ces écarts sont trop petits pour départager les moteurs.
- **Outils** : les quatre ont réussi les 10 appels d'outils et les 3 corrections de fichier en autonomie.

## Les pièges

- **Il lui faut beaucoup de RAM.** Au plus bas, il restait 1,9 Go libre sur notre PC de 32 Go, contre 5,3 à 7 Go avec les autres. Environ 12 Go de fichiers temporaires occupaient déjà la mémoire : fermez vos gros logiciels.
- **Il démarre lentement** : de 80 à 93 secondes pendant le test, contre 13 à 22 pour les autres. La toute première fois, il télécharge en plus environ 1,4 Go.
- **Il écourte la réflexion.** Quand la réponse a une longueur limitée, Strata arrête de réfléchir avant la fin pour garder la place de répondre. C'est arrivé 9 fois sur 70. Donnez-lui de la marge : sur les quatre exercices les plus durs, il passe de 11 à 17 réussites sur 20 avec une limite de 16 000 tokens au lieu de 4 000.

## Limites du test

- Un seul modèle, une seule machine, un seul réglage par moteur.
- La limite de 16 000 tokens n'a été essayée qu'avec Strata et Betelgeuse, qui obtient 13 sur 20. L'écart est trop mince pour conclure.
- Betelgeuse est à 96,5 ici et à 146,8 dans notre fiche Qwen4, qui repose sur une seule réponse courte. Ces vitesses dépendent beaucoup du texte demandé.
- Un [premier test plus petit](https://github.com/youluckk/local-llm-playbook/blob/main/content/raw/strata.json), deux jours avant, donnait 192,6 tokens par seconde à Strata.
