## L'idée

FLUX.2 Klein 4B crée des images à partir d'une phrase. Il est gratuit, sous licence Apache 2.0, et se télécharge sans compte. Nous l'utilisions déjà dans [notre usine à sites](test:usine-a-sites). Cette fois, nous voulions savoir ce qu'il sait faire, et ce qu'il rate.

## Comment ça marche

- **Dix demandes, trois essais chacune**, en 1024 × 1024. Chaque demande vise une difficulté connue : du texte, des mains, un comptage, des objets à placer, du verre.
- **Neuf images en plus**, en trois autres tailles, pour mesurer le temps.
- **Le programme** est ComfyUI, avec les fichiers compressés en fp8 : 9,3 Go en tout.
- **Le jugement** est fait à l'œil, image par image.

## Ce qu'on a vu

- **Vitesse** : 2,7 secondes pour une image de 1024 × 1024. La toute première demande 11 secondes, le temps de charger le modèle.
- **Réussi à chaque essai** : le renard, la théière en verre, la gravure, la rue sous la pluie, et les objets à placer.
- **Raté à chaque essai** : le texte et le comptage.
- **Entre les deux** : une photo de mains sur trois en montre une de trop. La galette de sarrasin est presque noire. Le cycle de l'eau est joli, mais faux.

## Ce qu'on a appris

- **Ajouter les textes après coup**, avec un logiciel de dessin ou dans la page web.
- **Faire plusieurs essais et choisir.** À moins de trois secondes l'image, c'est plus rapide que de chercher la phrase parfaite.
- **Regarder les détails** avant de publier, surtout les mains et les enseignes.

## Limites

- Trois essais par demande, c'est peu : un raté sur trois ne donne pas un taux d'erreur.
- Les demandes étaient en anglais. Nous n'avons pas essayé la retouche d'image.
- La carte était presque pleine : 11,5 Go utilisés au plus haut sur 12. Nous n'avons pas essayé avec moins.
