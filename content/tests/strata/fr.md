## Objectif

Comparer quatre configurations d'inférence sur le même GGUF, avec un MoE trop gros pour la VRAM, et isoler ce que le moteur apporte en débit, en énergie et en RAM.

## Stack

- **Modèle** : [Qwen4 35B-A3B](test:qwen4-35b-a3b), GGUF `UD-IQ3_XXS`, 26,8 Go.
- **Strata** v0.2.44 avec le draft DFlash2. Open source, pour Windows, Linux et macOS, avec une application et un serveur HTTP.
- **Betelgeuse** v0.10.0 avec DFlash2.
- **llama.cpp** b13528, avec et sans MTP. Le MTP (multi-token prediction) est un décodage spéculatif intégré au modèle : il propose plusieurs tokens, puis les vérifie.

## Protocole

- **Débit** : 20 réponses de 400 tokens (code, explication, JSON, récit), médiane mesurée côté client.
- **Contexte** : needle-in-a-haystack à 90 000 tokens, 3 runs.
- **Qualité** : 50 exercices notés automatiquement, 10 appels d'outils et 3 corrections de fichier par un agent.
- **Énergie** : carte graphique seule.

## Résultats

- **Débit** : 206,1 tokens/s avec Strata, contre 90,9 pour llama.cpp seul. De 164,7 sur un récit à 234,7 sur du code.
- **llama.cpp avec MTP** : 114,8 tokens/s, le meilleur réglage sans changer de moteur.
- **Contexte long** : à 90 000 tokens, 181 tokens/s contre 84,2 pour llama.cpp seul. Needle restitué à chaque run par les quatre configurations.
- **Énergie** : 0,95 joule par token, contre 1,72 pour llama.cpp seul.
- **Qualité** : 41 exercices sur 50 avec Strata, 43 avec Betelgeuse, 43 avec llama.cpp et MTP, 39 avec llama.cpp seul. Ces écarts ne sont pas significatifs.
- **Tool calling et agent** : 10 sur 10 et 3 sur 3 partout.

## La version 0.2.48

Même benchmark le 31 décembre, sur les mêmes fichiers.

- **Pas de gain chez nous** : 202,4 tokens/s, contre 206,1 avec la 0.2.44. À 90 000 tokens, 191,7 contre 181.
- **Qualité équivalente** : 43 exercices sur 50, contre 41.
- **Nouveau modèle testé** : [Mistral 5 Nano](test:mistral-5-nano), un MoE de 31,7 Go, à 79 tokens/s.

## Points d'attention

- **RAM** : il restait 1,9 Go libre au plus bas sur 32 Go, contre 5,3 à 7 Go avec les autres moteurs. Environ 12 Go de fichiers temporaires occupaient déjà la mémoire pendant ce benchmark.
- **Temps de chargement** : 80 à 93 secondes, contre 13 à 22 pour les autres. Deux jours plus tard, avec plus de RAM libre et la version 0.2.48, 21,5 secondes ont suffi. Le premier lancement télécharge aussi environ 1,4 Go.
- **Raisonnement écourté** : quand `max_tokens` est limité, Strata interrompt le raisonnement pour garder de la place à la réponse. C'est arrivé 9 fois sur 70. Passer de 4 000 à 16 000 tokens a donné 17 réussites sur 20 au lieu de 11 sur les exercices difficiles, puis l'inverse au second benchmark, 12 au lieu de 15. Nous ne pouvons pas conclure.

## Limites

- Un modèle, une machine, une configuration par moteur.
- Seuls Strata et Betelgeuse ont été testés avec 16 000 tokens. Betelgeuse obtient 13 sur 20, un écart trop mince pour conclure.
- Betelgeuse est à 96,5 tokens/s ici et à 146,8 dans notre fiche Qwen4, qui repose sur une seule réponse courte. Le taux d'acceptation du draft dépend beaucoup du texte généré.
- Un [premier benchmark plus petit](https://github.com/youluckk/local-llm-playbook/blob/main/content/raw/strata.json), deux jours avant, donnait 192,6 tokens/s à Strata.
