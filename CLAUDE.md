# Local LLM Playbook

Veille sur l'IA locale : on repère des modèles, moteurs et repos, on les teste sur un vrai PC (RTX 4070 SUPER 12 Go), on publie ce qu'on a mesuré. Le site est le produit. Le labo (dashboard + CLI) sert à refaire les tests.

Le but est d'aider tout le monde à bien utiliser les modèles locaux, quel que soit leur type : texte, image, vidéo, voix, 3D, modèles de décision (Jev, Laya). Le lecteur type est développeur ou à l'aise avec l'informatique, et découvre l'IA locale. Employer les termes techniques exacts (débit, prefill, cache KV, offload, quantification, tool calling, WER, zero-shot, fine-tuning…), dans des phrases simples et sans jargon inutile. Pas de périphrase pour débutant (« à chaque mot », « clé cachée »). Un terme propre à l'IA est relié au glossaire ou expliqué en une incise à sa première apparition. L'accueil et la page Tester restent guidés pas à pas.

## Où est quoi

- `content/` : source unique du contenu, lue par le site et par le labo.
  - `tests/<slug>/data.json` + `fr.md` + `en.md` : une fiche. `kind` dit si c'est un test (`model`, `engine`) ou une expérience (`experience`, ce qu'on a construit ou essayé). `domain` sert aux filtres du Journal, `related` relie les fiches entre elles.
  - `raw/*.json` : sorties brutes des benchmarks, nettoyées. Les fiches pointent dedans.
  - `news.json` : les nouvelles de la page Journal. Rempli seulement par `scripts/veille.py review` ou `discord`, après validation humaine.
  - `watch.json` : ce qu'on prévoit de tester ou qu'on a écarté (`to-test`, `tested`, `dismissed`), en bas de la page Journal.
  - `models.json` : les modèles proposés sur l'accueil, par usage, du mieux au moins bien classé dans les classements publics (`arena` pointe vers `raw/externe-lmarena.json`). Nos tests servent de preuve, jamais de critère : couvrir aussi les PC plus gros que le nôtre. `builds` va de la version la plus complète à la plus légère ; `squeezed` marque une version sous 4 bits sans mesure publiée de sa qualité ; `tested` est réservé à ce qui a une fiche, `claimed` à ce qu'un éditeur annonce.
  - `sources.json` : les sources suivies, lues par `scripts/veille.py`.
  - `glossary.json` : les notions expliquées simplement.
- `site/` : site Astro statique, FR sur `/`, EN sur `/en/`. L'accueil part du PC du visiteur, jamais du nôtre : détection (`src/lib/gpus.ts`), choix des options (`fit.ts`), étapes d'installation (`guide.ts`, `guide-text.ts`). Une nouvelle carte graphique s'ajoute dans `gpus.ts`, une étape se vérifie dans la documentation officielle de l'application. La page Tester (`Tests.astro`, `scripts/tester.ts`) suit quatre étapes : choisir, installer (`setup.ts`), connecter, mesurer (`bench.ts`, `bench-text.ts`). `hub.ts` cherche un modèle sur Hugging Face. Aucune requête avant un clic, aucune réponse de modèle interprétée comme du HTML, code généré exécuté dans un cadre isolé. La page Mesures (`Measures.astro`) dessine ses graphes directement depuis `content/raw/` : `experience-*.json` (nos expériences) et `externe-*.json` (scores recopiés d'un classement public, avec lien et date). Ce qui vient de notre PC et ce qui vient d'ailleurs restent dans deux parties séparées. Une couleur par famille de modèles (`families.ts`), la même partout. Une phrase de conclusion se relit quand les données changent, et reste factuelle. La page Journal (`Journal.astro`) réunit tests, expériences et nouvelles dans un seul fil, filtré et trié dans le navigateur ; les arcs dans la marge relient les fiches qui se citent.
- `core/`, `web/`, `playbook.py`, `verify_gguf.py` : le labo. Python stdlib et JS sans dépendance, à garder ainsi. Trois vues : Modèles, Essayer, Résultats. Il lit le glossaire et nos mesures dans `content/`. Dans `web/app.js`, jamais de `innerHTML` : le texte d'un modèle passe par `textContent`. Accès par clé (`core/security.py`), code généré isolé (`core/sandbox.py`).

- `docs/` : captures des README. `.github/workflows/` : vérifications à chaque push. `deploy/` : le conteneur qui sert le site, sans droits et sans accès sortant, derrière un tunnel Cloudflare.
- Sécurité du site : chaque page porte une politique (CSP, `astro.config.mjs`) qui n'accepte que nos fichiers. Pas de ressource externe, pas de script dans un attribut. Seule la page Tester peut joindre d'autres adresses. Le code écrit par un modèle tourne dans `public/isole.html`, sans réseau. Les en-têtes sont dans `deploy/nginx.conf`.

## Commandes

```bash
python3 scripts/check_content.py              # chiffres vs données brutes, données perso, FR/EN
python3 scripts/check_content.py --write      # régénère aussi le comparatif des README après une nouvelle fiche
python3 -m unittest discover tests            # labo et veille
python3 scripts/veille.py collect             # lit les sources, trie et résume (OPENROUTER_API_KEY, ou un modèle local)
python3 scripts/veille.py review              # publier, modifier ou écarter, une entrée à la fois
python3 scripts/veille.py discord             # la même validation par réactions Discord (clés dans results/veille/.env)
python3 scripts/veille.py --days 7            # liste brute ; --check pour l'état des sources
npm --prefix site run dev                     # site en local
deploy/mettre-en-ligne.sh                     # vérifie, construit, envoie sur le serveur (réglages dans deploy/.env) ; --retour pour la version précédente
python3 scripts/check_models.py               # tailles vs Hugging Face ; --write pour les mettre à jour
npm --prefix site run check && npm --prefix site test && npm --prefix site run build
./start.sh                                    # labo
python3 playbook.py publish <run_id> --slug x # mesure du labo -> brouillon de fiche
uv run scripts/mesure_voix.py erreurs <gguf> --fleurs <dossier> # transcription en français : erreurs, vitesse, silence (seul script avec dépendances)
python3 playbook.py experiment energy --publish <id> # ajoute un modèle aux graphes vitesse et électricité (aussi : offload, temperature)
```

## Règles

1. **Aucun chiffre sans source.** Une mesure porte `source.raw` + `source.paths` (pointeurs JSON vers `content/raw/`), ou `source.note` si seule une note de labo existe. Ne jamais arrondir vers le haut, estimer ou compléter de mémoire.
2. **Un débit va toujours avec son moteur, sa config et son contexte.** Deux moteurs donnent deux lignes.
3. **Regarder le résultat avant d'écrire « réussi ».** Une page ou une scène générée se vérifie avec une capture dans un vrai navigateur. Un validateur sans rendu ne suffit pas : voir `content/tests/one-shot-vs-agent`.
4. **Aucune donnée personnelle** : IP, chemins `/home/...`, e-mail, nom de machine.
5. **FR et EN ensemble**, dans le même commit.
6. **Ton sobre et technique.** Verdict d'abord, limites écrites, pas de superlatifs ni d'emojis. Une fiche suit toujours : Objectif, Stack, Protocole, Résultats, Points d'attention, Limites (pour un projet : Architecture à la place de Protocole, et Ce qu'on retient).
7. **Aucune nouvelle publiée sans validation.** Ne pas écrire dans `content/news.json` à la place de l'utilisateur sans son accord sur chaque entrée.
8. Un GGUF passe par `verify_gguf.py` avant d'être lancé.

Le repo peut devenir public : ne pas pousser, publier ni changer sa visibilité sans demande explicite.
