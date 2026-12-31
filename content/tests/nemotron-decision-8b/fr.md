## À quoi il sert

C'est un modèle de décision, comme [Laya](test:laya-cpu). On lui donne un texte et des réponses possibles, il en choisit une et indique à quel point il est sûr. Cela permet par exemple d'orienter un message vers le bon service ou de trier des titres, sans l'entraîner.

## Ce qu'on a vu

- **Decision Bench** est un test public de 1 071 questions en anglais. Il en réussit 948, soit 88,5 %. Laya, douze fois plus léger, en réussit 53,1 %.
- **Vitesse** : 0,12 seconde par question, et 0,035 seconde pour un simple titre.
- **Titres putaclic** : 84,7 % de bonnes réponses. Quand il se dit sûr à 90 % ou plus, il a raison 91,2 % du temps.
- **MOBIUS-1 Flash**, un concurrent récent, fait 91,5 % sur les questions sans image, contre 89,7 % ici. L'écart est trop mince pour conclure, et il met près d'une seconde par question avec notre installation.

## Les pièges

- **Il ne vérifie rien.** Sur des déclarations contrôlées par des journalistes, il distingue le vrai du faux dans 71,7 % des cas. Il juge la formulation, sans aller chercher les faits.
- **Les longs textes demandent plus de mémoire.** Au-delà de 4 096 tokens, il faut augmenter le réglage `-ub`. Notre carte passe alors de 8,6 à 11,5 Go occupés.
- **Une tâche unique peut se faire avec bien moins.** Un petit modèle entraîné le bat sur les titres putaclic : voir [notre essai](test:entrainer-laya).

## Limites du test

- Toutes les questions sont en anglais. Nous ne savons pas ce qu'il vaut en français.
- 122 questions s'accompagnent d'une image. Nous n'avons pas vérifié ce que le modèle en voyait.
- MOBIUS tournait avec un serveur écrit pour ce test, pas avec le moteur de ses auteurs. Il peut être plus rapide.
