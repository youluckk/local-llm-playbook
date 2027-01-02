## Objectif

Départager les meilleurs modèles de notre [benchmark commun](test:examen-commun), où plusieurs atteignent 19 ou 20 sur 20, avec des fonctions plus longues et plus piégeuses.

## Stack

- **Strata** v0.2.48 pour [Mistral 5 Nano](test:mistral-5-nano) en `IQ2_S` et [Qwen4](test:qwen4-35b-a3b) dans sa version « Dynamic v3.5 », avec le draft DFlash2.
- **llama.cpp** b13528 pour [Gemma 4 26B](test:gemma-4-26b) et [Nemotron](test:nemotron-cascade-3-heretic).
- **Correction** : le code généré est exécuté dans une sandbox, contre des tests unitaires. Une solution de référence les passe tous.

## Protocole

- **Huit fonctions Python, trois runs chacune** : évaluateur d'expressions, moteur de regex, planificateur cron, parseur JSON, affectation optimale, pavage par dominos, mini-tableur et application d'un patch.
- **Réglages** : température 1, `top_p` 0,95, `top_k` 20, raisonnement actif, `max_tokens` à 24 000.
- **Durée** : 60 minutes au plus par modèle. Gemma 4 26B a rendu 20 réponses et Nemotron 23.
- **En complément** : cinq textes en français, un run chacun, relus à la main.

## Résultats

- **Mistral 5 Nano** : 23 sur 24, en 146 secondes de latence médiane. Un seul échec, sur le mini-tableur.
- **Qwen4** : 10 sur 24, en 77 secondes. Il génère plus de tokens que Mistral, 15 700 contre 11 900, mais 2,6 fois plus vite.
- **Gemma 4 26B** : 7 sur 20, en 172 secondes. Aucune réussite sur cron, JSON, affectation, tableur et patch.
- **Nemotron** : 2 sur 23, en 121 secondes.

## Textes en français

Un mail de réclamation, une explication pour enfant, un résumé, un récit et une correction de fautes.

- **Gemma 4 26B** : le plus propre. Toutes les fautes du message sont corrigées, avec des explications justes.
- **Qwen4** : toutes les fautes corrigées aussi, mais un caractère chinois s'est glissé dans l'objet du mail.
- **Mistral 5 Nano** : clair et fidèle aux consignes. Il laisse une faute d'accord et donne une explication fausse, sur la cédille.
- **Nemotron** : il ajoute des fautes en corrigeant. Son récit a été coupé à 8 000 tokens, pendant le raisonnement.

## Ce qu'on retient

- **Un score parfait peut venir d'un benchmark trop facile.** Gemma 4 26B passe de 20 sur 20 à 7 sur 20, Nemotron de 19 sur 20 à 2 sur 23.
- **Un détail de syntaxe suffit à tout perdre.** Trois échecs viennent d'un antislash mal échappé dans une docstring : Python refuse le fichier avant d'exécuter la fonction.
- **Générer plus de tokens ne compense pas.** Gemma 4 26B en utilise 17 400 par réponse, contre 11 900 pour Mistral 5 Nano.

## Limites

- Trois runs par fonction. L'écart entre Qwen4 et Gemma 4 26B n'est pas significatif. Celui entre Mistral et les autres l'est.
- Ministral 3 14B Reasoning a été arrêté par l'heure limite après 7 réponses, dont 3 réussies. Nous ne le classons pas.
- Un seul run par texte en français : c'est une lecture, pas un score.
- Nemotron est une version « Heretic », modifiée pour moins refuser. Ses résultats peuvent différer de l'original. NVIDIA conseille aussi de désactiver `top_k`, ce que nous n'avons pas fait.
