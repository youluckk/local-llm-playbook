## Objectif

Faire tourner un MoE de 95B sur un GPU de 12 Go et 32 Go de RAM, et vérifier que la quantification à moins de 3 bits reste exploitable pour du code et du raisonnement.

## Stack

- **Modèle** : Mistral 5 Nano (NemoChonk Nano 95B-A7B Preview), 6,7B de paramètres actifs par token.
- **Quantification** : GGUF GSQ-RCO d'ISTA, `IQ2_S` (31,7 Go) et `IQ2_XXS` (26,2 Go).
- **Moteur** : [Strata](test:strata) v0.2.48, qui répartit les experts entre VRAM et RAM.
- **Contexte** : 131 072 tokens, cache KV en `q4_0`.

## Protocole

- **Débit** : 20 réponses courtes, médiane. Température 1, raisonnement actif.
- **Contexte** : needle-in-a-haystack à 70 000 tokens, 3 runs.
- **Qualité** : le [benchmark commun](test:examen-commun), soit 50 exercices puis 20 difficiles, 10 appels d'outils et 3 corrections de fichier par un agent.

## Résultats

- **Exercices** : 50 sur 50, puis 20 sur 20 sur les difficiles, avec les deux quantifications.
- **Débit** : 79 tokens/s en `IQ2_S`, 96,4 en `IQ2_XXS`.
- **Contexte long** : 76,6 tokens/s à 70 000 tokens en `IQ2_S`. Needle restitué à chaque run.
- **Tool calling** : 9 sur 10. Dans le cas manqué, la demande contenait deux actions et il n'a émis que le premier appel. Notre test s'arrête au premier tour : il aurait pu émettre le second ensuite.
- **Agent** : 3 corrections sur 3.

## IQ2_S ou IQ2_XXS

Notre benchmark sature et ne les départage pas. Nous conseillons `IQ2_S` d'après les [mesures d'ISTA](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF) : sur DeepSWE, un benchmark de code agentique, 70,8 pour le modèle d'origine, 68,1 pour `IQ2_S` et 57,5 pour `IQ2_XXS`.

## Points d'attention

- **RAM** : 28 Go étaient libres avant le chargement, 2,8 Go au plus bas. Fermez les applications lourdes.
- **MTP** : le décodage spéculatif n'apporte que 7 % ici, 84,8 tokens/s contre 79, et le premier chargement prend presque trois minutes.
- **`repeat_penalty`** : le serveur renvoie une erreur 400 si le client envoie ce paramètre. Retirez-le de la requête.
- **Licence** : MIT modifiée. Un accord avec Mistral est requis au-delà d'un milliard de dollars de revenus annuels, ou pour vendre l'accès au modèle.

## Limites

- Une seule machine, un seul moteur, des exercices courts. Un score parfait indique surtout que le benchmark est trop facile pour lui.
- Ni la vision, ni la qualité rédactionnelle en français n'ont été évaluées.
