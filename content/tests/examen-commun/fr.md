## L'idée

Chaque éditeur annonce de très bons scores, obtenus avec ses propres réglages. Nous voulions comparer les modèles chez nous : mêmes questions, même PC, même correction.

## Comment ça marche

- **Dix exercices**, posés cinq fois chacun : sept fonctions à écrire en Python, deux problèmes de logique, un message à transformer en données.
- **Une correction automatique** : le code est lancé dans une boîte isolée, et son résultat comparé à la bonne réponse.
- **Deux limites de longueur** : 4 000 tokens par réponse pour tout le monde, puis 16 000 sur les quatre exercices les plus difficiles. Le tableau plus bas montre ce second passage.

## Ce qu'on a vu

- **[Mistral 5 Nano](test:mistral-5-nano) ne se trompe jamais** : 50 sur 50, puis 20 sur 20. Il répond en 16 à 19 secondes sur les exercices difficiles.
- **[Gemma 4 26B](test:gemma-4-26b) réussit aussi les 20**, mais il lui faut 61 secondes par exercice.
- **[Qwen4](test:qwen4-35b-a3b) est le plus rapide et se trompe plus souvent** : 8 secondes, et 12 sur 20. Il choisit des solutions compliquées, ou casse son propre code avec un exemple mal écrit.
- **Ministral 3 14B est le plus faible** : 8 sur 20, et 31 sur 50 sur l'ensemble. C'est le seul qui répond sans réfléchir d'abord.
- **Outils** : tous réussissent au moins 9 demandes sur 10, et les trois corrections de fichier.

## Ce qu'on a appris

- **Laisser de la place pour réfléchir.** Avec 4 000 tokens, Gemma 4 26B rate 23 exercices sur 50, tous parce que la réponse est coupée. Sur les quatre plus difficiles, il passe de 3 à 20 réussites sur 20 avec 16 000 tokens.
- **La vitesse affichée ne dit pas le temps d'attente.** Gemma 4 26B écrit plus vite que Mistral 5 Nano, 112,6 tokens par seconde contre 96,4. Il répond pourtant quatre fois plus tard, car il réfléchit beaucoup plus longtemps.
- **Vérifier les réglages conseillés.** La température règle la part de hasard dans le choix des mots. Six modèles sur sept sont prévus pour 1. Pour Ministral, Mistral conseille moins de 0,1 : nous avons refait ses exercices ainsi. Le résultat a peu changé, 8 sur 20 au lieu de 7.

## Limites

- Vingt réponses par modèle, c'est peu. Un écart de deux ou trois réussites ne veut rien dire. Entre 20 et 12, il est net.
- Ce sont de petits exercices de programmation. Ils ne disent rien de l'écriture en français, ni d'un gros projet.
- Les moteurs diffèrent : Strata pour Mistral 5 Nano et Qwen4, llama.cpp pour les autres.
- Nemotron est une version modifiée pour moins refuser. Ses résultats peuvent différer de l'original.
