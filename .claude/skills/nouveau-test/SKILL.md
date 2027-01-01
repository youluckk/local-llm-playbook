---
name: nouveau-test
description: Transforme un résultat de benchmark du labo en fiche de test bilingue dans content/tests/. À utiliser après un benchmark, ou quand on demande d'écrire ou de publier une fiche.
---

# Nouvelle fiche de test

1. Si le benchmark n'existe pas encore : `python3 playbook.py bench <modele> --preset quick`. Il occupe le GPU plusieurs minutes, donc prévenir avant.
2. `python3 playbook.py publish <run_id> --slug <slug>` crée le brouillon : `content/raw/<slug>.json`, `data.json`, `fr.md`, `en.md`.
3. Lire les réponses du modèle dans `results/<run_id>.json`, pas seulement les scores. Si le modèle a produit une page ou une image, la rendre dans un navigateur et regarder.
4. Écrire `fr.md` puis `en.md`, avec les sections Objectif, Stack (modèle, quantification, moteur et version, options), Protocole (prompts, nombre de runs, métriques), Résultats, Points d'attention, Limites. Termes techniques exacts, phrases simples.
5. Renseigner `summary`, `verdict` (`keep`, `niche`, `skip`), `domain` (les sujets du filtre) et `related` (les fiches utilisées, une seule direction suffit), retirer `"draft": true`.
6. Passer l'entrée de `content/watch.json` à `tested` avec le `slug`.
7. `python3 playbook.py experiment energy --publish <modele>` ajoute le modèle aux graphes de la page Mesures. Il occupe le GPU une minute environ. Relire ensuite les phrases de conclusion de `site/src/views/Measures.astro`.
8. Si le modèle figure dans les classements cités (`externe-*.json`), relever son score à la source, avec la date.
9. `python3 scripts/check_content.py --write && npm --prefix site run build`, puis regarder la fiche et la page Journal dans les deux langues.

Une expérience (`"kind": "experience"`) décrit ce qu'on a construit ou essayé avec l'IA locale : Objectif, Stack, Architecture ou Protocole, Résultats, Ce qu'on retient, Limites. Verdict `works`, `wip` ou `finding`. La première image de `gallery` illustre le Journal : montrer aussi des ratés.
