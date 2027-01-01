## Objectif

Générer un site vitrine complet, textes et photos compris, à partir d'un brief de quelques lignes, sans appel à une API et avec 12 Go de VRAM.

## Stack

- **Textes** : [Qwen4 35B-A3B](test:qwen4-35b-a3b) `UD-IQ3_XXS`, servi par [Strata](test:strata).
- **Images** : [FLUX.2 Klein](test:flux2-klein) 4B fp8, via ComfyUI.
- **Contrôle des images** : `qwen3.5:9b` sur Ollama, qui vérifie que la photo correspond au brief.
- **Critique visuelle** : [Qwen3-VL 8B](test:qwen3-vl-8b), à partir des captures.
- **Contrôle du rendu** : un vrai navigateur, qui capture chaque page et mesure ses défauts.

## Architecture

1. Le LLM rédige les textes à partir du brief.
2. Un linter repère fautes, répétitions et promesses absentes du brief. Seules les phrases refusées sont régénérées.
3. Les images sont générées, puis vérifiées par le modèle de vision. Celles qui ne correspondent pas sont refaites.
4. Le code assemble la page. Prix, horaires et adresse sont injectés depuis le brief, sans passer par le LLM.
5. Le navigateur valide le rendu.

Un seul modèle tient en VRAM à la fois, donc les étapes sont séquentielles, avec chargement et déchargement entre elles.

## Résultats

- **Durée** : 15 min 55 s pour un lot de huit sites, dont 5 min 44 s pour les images et 3 min 38 s pour les textes.
- **Validation** : 3 sites sur 8 au premier passage. Une règle produisait des faux positifs : elle prenait les mots du brief pour une fuite de notre prompt. Une fois la règle et un défaut mobile corrigés, les huit sont passés avec le même contenu.
- **Hallucinations** : le modèle a inventé un essai gratuit et un « inclus dans le prix ». Le linter refuse désormais ces promesses si le brief ne les contient pas.

## Ce qu'on retient

- **Valider sur le rendu, pas sur les métriques.** Le premier lot passait presque tous les contrôles, avec cinq défauts évidents à l'écran.
- **Renvoyer la raison du rejet.** Sans elle, le LLM régénère la même erreur.
- **Décrire l'aspect, pas le nom.** FLUX.2 Klein ne connaît pas la galette de sarrasin : il faut décrire sa forme et sa couleur, et le résultat reste approximatif.
- **Ne pas se fier à un LLM juge sans vérification.** Le nôtre a signalé des mains déformées qui n'existaient pas.

## Limites

- Un seul run par site, avec des commerces fictifs.
- Une hallucination plausible peut passer tous les contrôles : une relecture humaine reste nécessaire.
- Le pipeline a été développé avec Claude Code, un assistant en ligne. Son code n'est pas dans ce repo.
