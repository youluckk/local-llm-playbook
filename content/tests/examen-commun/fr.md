## Objectif

Comparer des modèles locaux dans des conditions identiques : mêmes prompts, même machine, même correction. Les scores des éditeurs sont obtenus chacun avec leurs propres réglages.

## Stack

- **Strata** v0.2.48 pour [Mistral 5 Nano](test:mistral-5-nano) et [Qwen4](test:qwen4-35b-a3b), ce dernier avec le draft DFlash2.
- **llama.cpp** b13528 pour [Gemma 4 26B](test:gemma-4-26b) et [12B](test:gemma-4-12b), [Nemotron](test:nemotron-cascade-3-heretic), [Muse Glimmer](test:muse-glimmer-1-5-30b) et Ministral 3 14B.
- **Correction** : le code généré est exécuté dans une sandbox, contre des tests unitaires.

## Protocole

- **Dix exercices, cinq runs chacun** : sept fonctions Python, deux problèmes de logique, une extraction vers JSON. `max_tokens` à 4 000.
- **Quatre exercices difficiles, cinq runs chacun**, avec `max_tokens` à 16 000 : distance de Levenshtein, tri topologique, parsing CSV, parsing de durées. Le tableau des mesures porte sur cette série.
- **Température** : 1, sauf pour Ministral, à 0,05 comme le recommande Mistral. Raisonnement actif quand le modèle en a un.
- **En complément** : dix appels d'outils et trois corrections de fichier par un agent.

## Résultats

- **Mistral 5 Nano** : 50 sur 50, puis 20 sur 20, en 16 à 19 secondes par exercice difficile.
- **Gemma 4 26B** : 20 sur 20 aussi, mais 61 secondes par exercice.
- **Qwen4** : le plus rapide, 8 secondes, mais 12 sur 20. Il part sur des algorithmes trop complexes, ou casse la syntaxe avec un exemple mal échappé dans une docstring.
- **Ministral 3 14B** : 8 sur 20, et 31 sur 50. C'est le seul qui répond sans phase de raisonnement.
- **Tool calling et agent** : au moins 9 sur 10 et 3 sur 3 pour tous.

## Ce qu'on retient

- **Dimensionner `max_tokens` pour le raisonnement.** À 4 000, Gemma 4 26B échoue sur 23 exercices sur 50, tous tronqués. Sur les quatre difficiles, il passe de 3 à 20 réussites sur 20 avec 16 000.
- **Mesurer la latence de bout en bout, pas seulement le débit.** Gemma 4 26B génère plus vite que Mistral 5 Nano, 112,6 tokens/s contre 96,4, mais répond quatre fois plus tard : son raisonnement est bien plus long.
- **Appliquer le sampling recommandé.** Ministral demande une température sous 0,1. Nous avons relancé ses exercices dans ces conditions : 8 sur 20 au lieu de 7.

## Limites

- Vingt réponses par modèle : un écart de deux ou trois n'est pas significatif. Entre 20 et 12, il l'est.
- Des fonctions courtes et isolées, pas un vrai projet. Rien sur la rédaction en français.
- Les moteurs diffèrent selon les modèles : les débits ne comparent pas que les modèles.
- Qwen4 a été testé avec le GGUF d'avant le 28 décembre. Unsloth l'a republié depuis, en annonçant une meilleure précision.
- Nemotron est une version « Heretic », modifiée pour moins refuser. Ses résultats peuvent différer de l'original.
