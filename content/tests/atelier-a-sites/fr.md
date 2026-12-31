## L'idée

Notre [usine à sites](test:usine-a-sites) livre des pages propres, mais elles se ressemblent : le code décide de la structure et le modèle remplit les cases. L'atelier fait l'inverse. [Qwen4](test:qwen4-35b-a3b) imagine la page et en écrit tout le code.

## Comment ça marche

- **Un tirage de cartes** impose à chaque site une structure, une technique d'image, des polices et des couleurs : 19 structures, 18 techniques, 23 paires de polices et 10 familles de couleurs. Dans un lot, rien ne sort deux fois.
- **Des mécanismes déjà testés** sont fournis : un livre qui se feuillette, un bac de disques, des lettres découpées dans l'image. Le modèle les appelle au lieu de les réécrire.
- **Un contrôle dans un vrai navigateur**, sur ordinateur et sur téléphone, renvoie au modèle les défauts à corriger.

## Ce qu'on a vu

- Les quatre lots retenus comptent 19 sites, en 5 min 36 s chacun en moyenne, images comprises.
- **Laisser toute liberté ne suffit pas.** Le premier essai avait de vraies idées, mais des mots coupés en deux et des trous dans la page.
- **Les mécanismes verrouillés ont tout changé.** Quand le modèle pouvait les modifier, il en cassait les règles vitales.
- **Beaucoup de pages ont encore un défaut visible** : un nom dont les lettres se chevauchent, un prix caché par une photo, un écran presque vide.

## Ce qu'on a appris

Une note parfaite ne veut pas dire que la page est belle, ni même lisible. Le site du gîte n'avait aucun défaut selon notre contrôle, alors qu'une assiette cachait une partie de son nom. C'est la même leçon que pour [nos phares en 3D](test:one-shot-vs-agent) : il faut regarder.

## Limites

- Un seul tirage par site, avec des commerces inventés.
- Avec 19 structures, deux sites finiront par avoir le même mécanisme.
- Les consignes et les mécanismes ont été mis au point avec Claude Code, un assistant en ligne. Le code n'est pas dans ce repo.
