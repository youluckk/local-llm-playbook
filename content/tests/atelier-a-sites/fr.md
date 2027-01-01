## Objectif

Laisser le LLM écrire le layout et tout le code front-end, au lieu de remplir des templates comme dans [le premier pipeline](test:usine-a-sites), sans que les sites se ressemblent.

## Stack

- **Code et textes** : [Qwen4 35B-A3B](test:qwen4-35b-a3b) `UD-IQ3_XXS`, servi par [Strata](test:strata).
- **Images** : [FLUX.2 Klein](test:flux2-klein) via ComfyUI, détourage avec BiRefNet.
- **Contrôle des images** : `qwen3.5:9b` sur Ollama.
- **Contrôle du rendu** : un vrai navigateur, en formats ordinateur et mobile.

## Architecture

- **Contraintes tirées au sort** : chaque site reçoit une structure parmi 19, une technique d'image parmi 18, une paire de polices parmi 23 et une famille de couleurs parmi 10. Aucune répétition dans un même lot.
- **Composants fournis** : livre à feuilleter, bac de disques, texte découpé dans une image. Le modèle les appelle au lieu de les réécrire.
- **Boucle de correction** : les défauts mesurés dans le navigateur sont renvoyés au modèle.

## Résultats

- **Durée** : 19 sites sur les quatre lots retenus, 5 min 36 s par site en moyenne, images comprises.
- **Sans contraintes** : le premier essai avait de bonnes idées, mais des mots coupés en deux et des trous dans la page.
- **Composants verrouillés** : c'est ce qui a le plus amélioré les sorties. Quand le modèle pouvait les modifier, il cassait leurs règles essentielles.
- **Défauts restants** : beaucoup de pages en ont encore un visible, comme des lettres qui se chevauchent, un prix masqué par une photo ou un écran presque vide.

## Ce qu'on retient

Zéro défaut détecté ne garantit pas un rendu lisible. Le site du gîte passait tous les contrôles, alors qu'une assiette masquait une partie de son nom. Même conclusion que pour [les scènes 3D vides](test:one-shot-vs-agent) : il faut regarder la capture.

## Limites

- Un seul run par site, avec des commerces fictifs.
- Avec 19 structures, deux sites finiront par partager le même composant.
- Les prompts et les composants ont été mis au point avec Claude Code, un assistant en ligne. Le code n'est pas dans ce repo.
