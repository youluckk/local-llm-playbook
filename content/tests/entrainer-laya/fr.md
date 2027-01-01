## Objectif

Vérifier si un petit modèle fine-tuné sur une seule tâche bat un modèle généraliste plus gros en zero-shot, et mesurer ce que vaut son score hors de sa distribution d'entraînement.

## Stack

- **Modèle** : [Laya](test:laya-cpu), un modèle de décision, avec laya 0.7.1 (PyTorch, CUDA).
- **Entraînement** : l'outil officiel `laya.train`, 4 époques, micro-batchs de 8.
- **Baselines** : [Nemotron 3.5 Decision 8B](test:nemotron-decision-8b) en zero-shot, et un classifieur TF-IDF entraîné sur les mêmes exemples.

## Protocole

Classification binaire sur deux tâches, le putaclic puis les fake news. Chaque jeu de test contient 1 000 textes en anglais, équilibrés et absents de l'entraînement : le hasard donne 50 %. Pour les fake news, le modèle est aussi évalué sur deux datasets d'autres sources.

## Résultats

- **Putaclic** : 62,7 % d'exactitude en zero-shot, 93,7 % après 100 exemples, 98,7 % après 2 000.
- **Contre Nemotron 8B** : 84,7 % en zero-shot, avec une latence quatre fois plus élevée.
- **Coût** : 11,9 secondes d'entraînement pour 100 exemples, 98,7 secondes pour 2 000, avec un peu plus de 8 Go de VRAM.
- **Contre TF-IDF** : 94,5 % avec 2 000 exemples, donc assez proche. Avec 100 exemples, la baseline reste à 55,2 %.

## Échec hors distribution

Sur les fake news, le modèle atteint 99,6 % quand le test vient de la même source que l'entraînement. Il tombe à 54,1 % sur des déclarations vérifiées par des journalistes, et à 57,6 % sur des tweets à propos du Covid, presque au niveau du hasard.

Il est aussi très mal calibré : 98,6 % de confiance moyenne sur les déclarations. Il a probablement appris le style de la source, pas la véracité.

## Quand fine-tuner un petit modèle

- La sortie est un label dans une liste fermée.
- L'information nécessaire se trouve dans le texte d'entrée.
- Vous avez des centaines d'exemples fiables, issus de plusieurs sources.
- Le volume d'appels est élevé et la latence compte.

Sinon, un modèle généraliste est plus sûr. Dans tous les cas, évaluez sur une source absente de l'entraînement.

## Limites

- Datasets en anglais, un seul entraînement par taille.
- Le second jeu de test sur le putaclic était mal étiqueté et a été écarté. La généralisation des 98,7 % à d'autres sites n'est donc pas mesurée.
