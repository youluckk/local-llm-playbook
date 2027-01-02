## Objectif

Comparer des modèles locaux dans des conditions identiques : mêmes prompts, même machine, même correction. Les scores des éditeurs sont obtenus chacun avec leurs propres réglages.

## Stack

- **Strata** v0.2.48 pour [Mistral 5 Nano](test:mistral-5-nano) et [Qwen4](test:qwen4-35b-a3b), ce dernier avec le draft DFlash2.
- **llama.cpp** b13528 pour [Gemma 4 26B](test:gemma-4-26b) et [12B](test:gemma-4-12b), [E4B](test:gemma-4-e4b), [Nemotron](test:nemotron-cascade-3-heretic), [Muse Glimmer](test:muse-glimmer-1-5-30b), [Qwen3.5 9B](test:qwen3-5-9b), Qwen3.8 27B, Devstral Small 2 et les deux Ministral 3 14B.
- **Correction** : le code généré est exécuté dans une sandbox, contre des tests unitaires.

## Protocole

- **Dix exercices, cinq runs chacun** : sept fonctions Python, deux problèmes de logique, une extraction vers JSON. `max_tokens` à 4 000.
- **Quatre exercices difficiles, cinq runs chacun**, avec `max_tokens` à 16 000 : distance de Levenshtein, tri topologique, parsing CSV, parsing de durées. Le tableau des mesures porte sur cette série.
- **Température** : 1, sauf pour Ministral (0,05) et Devstral (0,15), comme le recommande Mistral. `top_p` à 0,95 et `top_k` à 20 pour tous, même quand l'éditeur conseille autre chose. Raisonnement actif quand le modèle en a un.
- **En complément** : dix appels d'outils et trois corrections de fichier par un agent.

## Résultats

- **Mistral 5 Nano** : 50 sur 50, puis 20 sur 20, en 16 à 34 secondes par exercice difficile selon la quantification.
- **Gemma 4 26B** : 20 sur 20 aussi, mais 61 secondes par exercice.
- **Qwen4** : le plus rapide, 8 secondes, mais 12 sur 20. Il part sur des algorithmes trop complexes, ou casse la syntaxe avec un exemple mal échappé dans une docstring. La version republiée le 28 décembre fait 13 sur 20 : pas d'écart significatif.
- **Petites cartes** : Qwen3.5 9B réussit 16 sur 20 et Gemma 4 E4B 15 sur 20, en 15 à 16 secondes.
- **Ministral 3 14B** : 8 sur 20 sans raisonnement. Sa version Reasoning passe à 19 sur 20, mais en 208 secondes.
- **Devstral Small 2** : 14 sur 20 sans raisonnement, en 8 secondes. Il échoue 5 fois sur 5 sur le tri topologique.
- **Qwen3.8 27B** : 10 sur 17 une fois compressé à 9,4 Go, dont 5 réponses coupées. Nous ne le conseillons pas sur 12 Go.
- **Tool calling et agent** : au moins 9 sur 10 et 3 sur 3 pour tous.

## Ce qu'on retient

- **Dimensionner `max_tokens` pour le raisonnement.** À 4 000, Gemma 4 26B échoue sur 23 exercices sur 50, tous tronqués. Sur les quatre difficiles, il passe de 3 à 20 réussites sur 20 avec 16 000. Ministral Reasoning a 38 réponses tronquées sur 50.
- **Mesurer la latence de bout en bout, pas seulement le débit.** Gemma 4 26B génère plus vite que Mistral 5 Nano, 112,6 tokens/s contre 96,4, mais répond quatre fois plus tard : son raisonnement est bien plus long.
- **Appliquer le sampling recommandé.** Ministral demande une température sous 0,1. Nous avons relancé ses exercices dans ces conditions : 8 sur 20 au lieu de 7.

## Limites

- Vingt réponses par modèle, 17 pour Qwen3.8 27B, arrêté au bout de 110 minutes : un écart de deux ou trois n'est pas significatif. Entre 20 et 12, il l'est.
- Des fonctions courtes et isolées : plusieurs modèles saturent. Un [benchmark plus difficile](test:examen-dur) les départage.
- Les moteurs diffèrent selon les modèles : les débits ne comparent pas que les modèles.
- Nemotron est une version « Heretic », modifiée pour moins refuser. Ses résultats peuvent différer de l'original.
