## L'idée

Un petit modèle qui ne sait faire qu'une chose peut-il battre un gros modèle qui sait tout faire ? Nous avons entraîné [Laya](test:laya-cpu), un modèle de décision très léger, sur deux tâches : repérer les titres putaclic, puis repérer les fausses informations.

Entraîner veut dire ici montrer au modèle des exemples déjà étiquetés, pour qu'il ajuste ses réglages internes. On parle aussi de « finetuning ». Chaque test porte sur 1 000 textes en anglais qu'il n'a jamais vus. Répondre au hasard donnerait 50 %.

## Ce qu'on a vu

- **Titres putaclic** : 62,7 % de bonnes réponses avant, 93,7 % après 100 exemples, 98,7 % après 2 000.
- **Le gros modèle est battu.** [Nemotron 8B](test:nemotron-decision-8b), sans entraînement, s'arrête à 84,7 % et met quatre fois plus de temps par titre.
- **C'est à la portée d'un PC de joueur.** L'entraînement prend 11,9 secondes pour 100 exemples et 98,7 secondes pour 2 000, avec un peu plus de 8 Go de VRAM.
- **Un outil bien plus simple s'en approche.** Un classifieur classique, qui compte les mots, atteint 94,5 % avec les mêmes 2 000 exemples. Avec 100 exemples, il reste à 55,2 %.

## Le piège

Sur les fausses informations, le score monte à 99,6 %. Il est trompeur : les textes du test viennent de la même source que les exemples.

Sur des déclarations vérifiées par des journalistes, le même modèle tombe à 54,1 %. Sur des tweets à propos du Covid, à 57,6 %. C'est presque le hasard, et il ne s'en rend pas compte : il se dit sûr à 98,6 % en moyenne sur les déclarations. Il a probablement appris le style d'un site, pas à reconnaître le vrai.

## Quand choisir un petit modèle entraîné

- La réponse fait partie d'une liste fixe : oui ou non, une catégorie, une note.
- Elle se lit dans le texte, sans rien chercher ailleurs.
- Vous avez des centaines d'exemples fiables, venant de plusieurs sources.
- Vous l'appelez très souvent et la réponse doit être immédiate.

Sinon, un modèle généraliste est plus sûr. Dans tous les cas, testez sur une source que le modèle n'a jamais vue.

## Limites du test

- Textes en anglais seulement, un entraînement par taille.
- Pour le putaclic, notre second jeu de test était mal étiqueté et nous l'avons écarté. Nous ne savons donc pas si ce score tient sur d'autres sites.
