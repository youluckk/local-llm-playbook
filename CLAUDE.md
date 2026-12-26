# Local LLM Playbook

Veille sur l'IA locale : on repère des modèles, moteurs et repos, on les teste sur un vrai PC (RTX 4070 SUPER 12 Go), on publie ce qu'on a mesuré. Le site est le produit. Le labo (dashboard + CLI) sert à refaire les tests.

## Où est quoi

- `content/` : source unique du contenu, lue par le site et par le labo.
  - `tests/<slug>/data.json` + `fr.md` + `en.md` : une fiche de test.
  - `raw/*.json` : sorties brutes des benchmarks, nettoyées. Les fiches pointent dedans.
  - `watch.json` : la veille (`to-test`, `tested`, `dismissed`).
  - `glossary.json` : les notions expliquées simplement.
- `site/` : site Astro statique, FR sur `/`, EN sur `/en/`.
- `core/`, `web/`, `playbook.py`, `verify_gguf.py` : le labo. Python stdlib et JS sans dépendance, à garder ainsi.

## Commandes

```bash
python3 scripts/check_content.py              # chiffres vs données brutes, données perso, FR/EN
python3 -m unittest discover tests            # labo
npm --prefix site run dev                     # site en local
npm --prefix site run check && npm --prefix site run build
./start.sh                                    # labo
```

## Règles

1. **Aucun chiffre sans source.** Une mesure porte `source.raw` + `source.path` (pointeur JSON vers `content/raw/`), ou `source.note` si seule une note de labo existe. Ne jamais arrondir vers le haut, estimer ou compléter de mémoire.
2. **Un débit va toujours avec son moteur, sa config et son contexte.** Deux moteurs donnent deux lignes.
3. **Regarder le résultat avant d'écrire « réussi ».** Une page ou une scène générée se vérifie avec une capture dans un vrai navigateur. Un validateur sans rendu ne suffit pas : voir `content/tests/one-shot-vs-agent`.
4. **Aucune donnée personnelle** : IP, chemins `/home/...`, e-mail, nom de machine.
5. **FR et EN ensemble**, dans le même commit.
6. **Ton sobre.** Verdict d'abord, limites écrites, pas de superlatifs ni d'emojis.
7. Un GGUF passe par `verify_gguf.py` avant d'être lancé.

Le repo peut devenir public : ne pas pousser, publier ni changer sa visibilité sans demande explicite.
