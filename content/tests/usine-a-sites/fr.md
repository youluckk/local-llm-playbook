## L'idée

Un petit commerce décrit son activité en quelques lignes : nom, ville, horaires, tarifs. L'usine en fait un site complet, avec ses textes et ses photos. La fabrication ne demande aucun service en ligne : tout tourne sur notre carte de 12 Go.

## Comment ça marche

- **Les textes** sont écrits par [Qwen4](test:qwen4-35b-a3b), lancé avec [Strata](test:strata).
- **Une relecture automatique** cherche les fautes, les répétitions et les promesses absentes de la description. Le modèle réécrit seulement les phrases refusées.
- **Les photos** sont créées par FLUX.2 Klein. Un autre modèle les regarde, et celles qui montrent autre chose sont refaites.
- **Les prix, les horaires et l'adresse** sont recopiés par le code. Le modèle n'y touche jamais.
- **Un vrai navigateur** ouvre chaque page, la photographie et mesure ses défauts.

Un seul modèle tient à la fois sur la carte : l'usine les charge l'un après l'autre.

## Ce qu'on a vu

- Un lot de huit sites prend 15 minutes et 55 secondes, dont 5 min 44 s de photos et 3 min 38 s de textes.
- Au premier contrôle de ce lot, 3 sites sur 8 passaient. Une de nos règles était mauvaise : elle prenait les mots du client pour une copie de nos consignes. Une fois la règle et un défaut sur mobile corrigés, les huit sont passés avec le même contenu.
- Le modèle a inventé un essai gratuit et un « inclus dans le prix ». Ces promesses sont maintenant refusées si la description ne les contient pas.

## Ce qu'on a appris

- **Regarder avant de croire les chiffres.** Le premier lot avait presque tout bon sur le papier, et cinq défauts évidents à l'écran.
- **Expliquer un refus.** Tant qu'on ne disait pas au modèle pourquoi sa phrase était refusée, il refaisait la même erreur.
- **Décrire ce qu'on veut voir.** Le modèle d'images ne connaît pas les galettes de sarrasin : il faut décrire leur aspect, et le résultat reste approximatif.
- **Se méfier d'un juge automatique.** Notre modèle chargé de critiquer les pages a signalé des mains déformées qui n'existaient pas.

## Limites

- Un seul tirage par commerce, et des commerces inventés.
- Le modèle peut encore ajouter un détail plausible et faux que rien ne détecte. Il faut relire avant de publier.
- L'usine a été mise au point avec l'aide de Claude Code, un assistant en ligne. Son code n'est pas dans ce repo.
