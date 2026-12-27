## À quoi il sert

C'est le modèle qu'on garde chargé pour coder et pour interroger de gros fichiers. Il pèse 17,6 Go, donc plus que la carte graphique. Il reste pourtant rapide, car il n'active qu'environ 3 milliards de paramètres sur 30 à chaque mot : les parties utiles restent sur la carte, le reste attend en RAM.

## Ce qu'on a vu

- La mémoire bouge à peine quand le texte s'allonge : 11,3 Go au chargement, 11,5 Go avec 100 000 tokens.
- Une clé cachée au milieu de 100 000 tokens est retrouvée exactement.
- Avec 32 Go de RAM, la machine doit garder une bonne partie du modèle en mémoire système. Ne comptez pas lancer d'autres applications lourdes à côté.

## Les pièges

- Une marge de VRAM trop faible (`-fitt 384`) a provoqué un plantage vers 49 000 tokens. `-fitt 512` a tenu jusqu'à 100 000.
- D'après nos notes de labo, `--spec-type ngram-cache` ralentit ce modèle d'environ un quart. `ngram-mod` l'accélère un peu sur du code.
- `--reasoning-budget` coupe la réflexion et fait échouer les appels d'outils.
- En création web d'un seul coup, il ignore une partie des consignes. Voir [le test des pages et du phare](test:one-shot-vs-agent).

## Limites du test

Une seule machine, une mesure par longueur de texte. La version testée est « Heretic », modifiée pour ne plus refuser. Nous n'avons pas comparé ses réponses à celles du modèle NVIDIA d'origine.
