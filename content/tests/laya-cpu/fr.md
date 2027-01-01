## Objectif

Router des requêtes et détecter des injections de prompt sur CPU, pour laisser toute la VRAM au modèle principal.

## Stack

- **Modèle** : Laya, un modèle de décision. Il ne génère pas de texte : il renvoie un label parmi une liste fermée, avec un score de confiance.
- **Moteur** : llama.cpp b13528, CPU seul (`-ngl 0 -t 8`), GGUF `Q8_0`.

## Protocole

Cinq messages, 20 appels chacun, latence médiane. Chaque requête réaliste pose deux questions : vers quel modèle router, et s'agit-il d'une injection ?

## Résultats

- **Latence** : 48 ms pour un choix simple, 137 à 162 ms pour un routage réaliste avec deux questions. Elle dépend surtout du nombre de tokens en entrée.
- **Routage** : 3 requêtes sur 4 bien classées. « Rappelle-moi la commande git pour voir les 5 derniers commits » part à tort vers l'agent de code.
- **Injection** : score de 0,99 sur notre exemple. Une requête de code légitime obtient déjà 0,37, donc le seuil d'alerte doit être élevé.

## Points d'attention

- **Modèle entraîné pour l'anglais.** Plusieurs de nos messages étaient en français, ce qui le pénalise. Les auteurs proposent [Laya Multilingual](https://huggingface.co/convaiinnovations/laya-multilingual), que nous n'avons pas encore testé.
- **Faible en zero-shot** : 53,1 % d'exactitude sur [1 071 questions en anglais](test:nemotron-decision-8b). Après [fine-tuning sur une tâche](test:entrainer-laya), il devient très bon.
- **Latence annoncée trop basse** : nos premières notes donnaient 35 à 49 ms. C'est valable pour une question courte, pas pour un cas réel.

## Limites

Cinq messages suffisent pour mesurer une latence, pas pour évaluer une exactitude.
