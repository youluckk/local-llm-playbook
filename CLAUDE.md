# Local LLM Playbook

Veille sur l'IA locale : on repère des modèles, moteurs et repos, on les teste sur un vrai PC (RTX 4070 SUPER 12 Go), on publie ce qu'on a mesuré. Le site est le produit. Le labo (dashboard + CLI) sert à refaire les tests.

Le but est d'aider tout le monde à bien utiliser les modèles locaux, quel que soit leur type : texte, image, vidéo, voix, 3D, modèles de décision (Jev, Laya). Le lecteur type débute : il doit comprendre les notions, savoir ce que son propre PC peut faire, et pouvoir aller en profondeur s'il le veut. Expliquer chaque terme technique ou le relier au glossaire.

## Où est quoi

- `content/` : source unique du contenu, lue par le site et par le labo.
  - `tests/<slug>/data.json` + `fr.md` + `en.md` : une fiche de test.
  - `raw/*.json` : sorties brutes des benchmarks, nettoyées. Les fiches pointent dedans.
  - `watch.json` : la veille (`to-test`, `tested`, `dismissed`).
  - `models.json` : les modèles proposés sur l'accueil, par usage et dans notre ordre de préférence. `builds` va de la version la plus complète à la plus légère ; `tested` est réservé à ce qui a une fiche, `claimed` à ce qu'un éditeur annonce.
  - `sources.json` : les sources suivies, lues par `scripts/veille.py`.
  - `glossary.json` : les notions expliquées simplement.
- `site/` : site Astro statique, FR sur `/`, EN sur `/en/`. L'accueil part du PC du visiteur, jamais du nôtre : détection (`src/lib/gpus.ts`), choix des options (`fit.ts`), étapes d'installation (`guide.ts`, `guide-text.ts`). Une nouvelle carte graphique s'ajoute dans `gpus.ts`, une étape se vérifie dans la documentation officielle de l'application. La page Tester (`bench.ts`, `bench-text.ts`) parle au serveur local du visiteur : aucune requête avant un clic, aucune réponse de modèle interprétée comme du HTML, code généré exécuté dans un cadre isolé. La page Mesures (`Measures.astro`) dessine ses graphes directement depuis `content/raw/` : `experience-*.json` (nos expériences) et `externe-*.json` (scores recopiés d'un classement public, avec lien et date). Une phrase de conclusion se relit quand les données changent.
- `core/`, `web/`, `playbook.py`, `verify_gguf.py` : le labo. Python stdlib et JS sans dépendance, à garder ainsi. Trois vues : Modèles, Essayer, Résultats. Il lit le glossaire et nos mesures dans `content/`. Dans `web/app.js`, jamais de `innerHTML` : le texte d'un modèle passe par `textContent`. Accès par clé (`core/security.py`), code généré isolé (`core/sandbox.py`).

- `docs/` : captures des README. `.github/workflows/` : vérifications à chaque push, mise en ligne manuelle uniquement.

## Commandes

```bash
python3 scripts/check_content.py              # chiffres vs données brutes, données perso, FR/EN
python3 scripts/check_content.py --write      # régénère aussi le comparatif des README après une nouvelle fiche
python3 -m unittest discover tests            # labo et veille
python3 scripts/veille.py --days 7            # nouveautés ; --check pour l'état des sources
npm --prefix site run dev                     # site en local
python3 scripts/check_models.py               # tailles vs Hugging Face ; --write pour les mettre à jour
npm --prefix site run check && npm --prefix site test && npm --prefix site run build
./start.sh                                    # labo
python3 playbook.py publish <run_id> --slug x # mesure du labo -> brouillon de fiche
python3 playbook.py experiment energy --publish <id> # ajoute un modèle aux graphes vitesse et électricité (aussi : offload, temperature)
```

## Règles

1. **Aucun chiffre sans source.** Une mesure porte `source.raw` + `source.paths` (pointeurs JSON vers `content/raw/`), ou `source.note` si seule une note de labo existe. Ne jamais arrondir vers le haut, estimer ou compléter de mémoire.
2. **Un débit va toujours avec son moteur, sa config et son contexte.** Deux moteurs donnent deux lignes.
3. **Regarder le résultat avant d'écrire « réussi ».** Une page ou une scène générée se vérifie avec une capture dans un vrai navigateur. Un validateur sans rendu ne suffit pas : voir `content/tests/one-shot-vs-agent`.
4. **Aucune donnée personnelle** : IP, chemins `/home/...`, e-mail, nom de machine.
5. **FR et EN ensemble**, dans le même commit.
6. **Ton sobre.** Verdict d'abord, limites écrites, pas de superlatifs ni d'emojis.
7. Un GGUF passe par `verify_gguf.py` avant d'être lancé.

Le repo peut devenir public : ne pas pousser, publier ni changer sa visibilité sans demande explicite.
