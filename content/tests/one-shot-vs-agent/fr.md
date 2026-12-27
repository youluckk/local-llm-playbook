## Ce qu'on a demandé

Deux fichiers HTML autonomes, sans aucune ressource externe : le site d'un atelier de torréfaction et de céramique, puis un phare en 3D à faire tourner à la souris. Chaque modèle a eu un essai. Nemotron a aussi travaillé avec des outils, pour écrire, vérifier et corriger son fichier en 8 étapes au plus.

## Ce qu'on a vu

- **Pages web.** Les quatre s'affichent. Celle de Muse Glimmer est la plus aboutie. Celle de Nemotron va chercher 5 fichiers sur internet malgré l'interdiction.
- **Phares.** Aucun des quatre ne s'affiche correctement, même en tournant la caméra et en zoomant.
- **Agent.** Les outils ont aidé Nemotron à livrer une page autonome. Pour le phare, il s'est arrêté à la 8e étape avec une erreur de syntaxe. Le fichier a été corrigé ensuite, hors du test, et l'image reste coincée dans un coin.

## Pourquoi nous nous étions trompés

Notre validateur exécutait le code dans un faux navigateur et comptait les tracés. Beaucoup de tracés et zéro erreur donnaient « réussi ». Il ne regardait jamais l'image. Deux phares invisibles sont donc passés.

Depuis, un résultat visuel n'est validé qu'après une capture dans un vrai navigateur.

## Limites du test

Un seul essai par modèle et par consigne. Un autre tirage pourrait donner mieux. Nous n'avons pas cherché la cause de chaque écran vide.
