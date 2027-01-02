## Objectif

Faire tourner un MoE de 95B sur un GPU de 12 Go et 32 Go de RAM, et vérifier que la quantification à moins de 3 bits reste exploitable pour du code et du raisonnement.

## Stack

- **Modèle** : Mistral 5 Nano (NemoChonk Nano 95B-A7B Preview), 6,7B de paramètres actifs par token.
- **Quantification** : GGUF GSQ-RCO d'ISTA, `IQ2_S` (31,7 Go), `IQ2_XXS` (26,2 Go), `IQ3_XXS` (34,5 Go) et `IQ3_S` (37,2 Go).
- **Moteurs** : [Strata](test:strata) v0.2.48 pour tous les tests de qualité, avec 131 072 tokens de contexte et un cache KV en `q4_0`. llama.cpp b13528 pour le débit seulement, avec 32 768 tokens. Les deux répartissent le modèle entre VRAM et RAM.

## Protocole

- **Débit** : 20 réponses courtes, médiane. Température 1, raisonnement actif.
- **Contexte** : needle-in-a-haystack à 70 000 tokens, 3 runs.
- **Qualité** : le [benchmark commun](test:examen-commun), soit 50 exercices puis 20 difficiles, 10 appels d'outils et 3 corrections de fichier par un agent. Puis un [benchmark plus difficile](test:examen-dur) et 8 tâches de DeepSWE, en `IQ2_S` uniquement.

## Résultats

- **Exercices** : 50 sur 50, puis 20 sur 20 sur les difficiles, avec les quatre quantifications.
- **Benchmark difficile** : 23 sur 24, loin devant Qwen4 (10 sur 24) et Gemma 4 26B (7 sur 20).
- **Débit avec Strata** : 96,4 tokens/s en `IQ2_XXS`, 79 en `IQ2_S`, 70 en `IQ3_XXS` et 43,8 en `IQ3_S`.
- **Débit avec llama.cpp** : 43,9 tokens/s en `IQ2_S`, 48,5 en `IQ2_XXS`, en médiane sur 4 réponses. C'est le moteur de LM Studio, qui propose aussi ce modèle.
- **Contexte long** : 76,6 tokens/s à 70 000 tokens en `IQ2_S`. Needle restitué à chaque run.
- **Tool calling** : 9 sur 10, et 10 sur 10 en `IQ3_S`. Dans le cas manqué, la demande contenait deux actions et il n'a émis que le premier appel. Notre test s'arrête au premier tour : il aurait pu émettre le second ensuite.
- **Agent** : 3 corrections sur 3.

## DeepSWE : 6 tâches sur 8

DeepSWE demande d'ajouter une fonction à un vrai projet open source. Des tests cachés vérifient ensuite le résultat.

- **Conditions** : mini-swe-agent, dans un conteneur sans Internet. Nous avons écarté les 23 tâches signalées comme défectueuses par Epoch AI, puis tiré les autres au sort.
- **Résultat** : 6 réussites sur 8, en 22 minutes de durée médiane par tâche.
- **Deux échecs de peu** : 136 tests sur 137 pour l'un, 84 sur 85 pour l'autre. Aucun test existant n'a été cassé.
- **Portée** : la série s'est interrompue pendant la neuvième tâche. Huit tâches ne donnent pas un score comparable au classement officiel. [Détail par tâche](https://github.com/youluckk/local-llm-playbook/blob/main/content/raw/deepswe-mistral-5-nano.json).

## Quelle quantification choisir

Notre benchmark commun sature et ne les départage pas. Nous conseillons `IQ2_S` d'après les [mesures d'ISTA](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF) : sur DeepSWE, 70,8 pour le modèle d'origine, 69,9 pour `IQ3_S`, 69 pour `IQ3_XXS`, 68,1 pour `IQ2_S` et 57,5 pour `IQ2_XXS`. Passer à `IQ3_S` coûte 44 % du débit pour moins de deux points.

## Points d'attention

- **RAM** : 28 Go étaient libres avant le chargement, 2,8 Go au plus bas en `IQ2_S` et 2,6 en `IQ3_S`. Fermez les applications lourdes.
- **MTP** : le décodage spéculatif n'apporte que 7 % ici, 84,8 tokens/s contre 79, et le premier chargement prend presque trois minutes.
- **`repeat_penalty`** : le serveur renvoie une erreur 400 si le client envoie ce paramètre. Retirez-le de la requête.
- **Licence** : MIT modifiée. Un accord avec Mistral est requis au-delà d'un milliard de dollars de revenus annuels, ou pour vendre l'accès au modèle.

## Limites

- Une seule machine, et une qualité évaluée avec Strata uniquement.
- Le français n'a été jugé que sur [cinq textes](test:examen-dur) : clairs, avec une faute laissée dans une correction. La vision n'a pas été évaluée.
