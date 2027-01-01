## Objectif

Comparer la génération de front-end en one-shot par trois modèles locaux, puis mesurer ce qu'apporte une boucle agent avec outils.

## Stack

- **Modèles** : Muse Glimmer et Nemotron sur llama.cpp b13528, Qwen4 sur Betelgeuse v0.10.0 avec DFlash2.
- **Agent** : Nemotron avec des outils MCP pour écrire, valider et corriger son fichier, en 8 étapes au plus.
- **Validation** : un script qui exécute le code dans un navigateur simulé, puis une capture dans un vrai navigateur.

## Protocole

Deux fichiers HTML autonomes à produire, sans ressource externe : le site d'un atelier de torréfaction et de céramique, puis une scène 3D avec un phare que l'on fait tourner à la souris. Un run par modèle et par prompt.

## Résultats

- **Pages web** : les quatre s'affichent. Celle de Muse Glimmer est la plus aboutie. Celle de Nemotron en one-shot charge 5 fichiers externes malgré la contrainte.
- **Scènes 3D** : aucune des quatre n'affiche correctement le phare, même en déplaçant la caméra.
- **Agent** : la boucle corrige les dépendances externes de la page. Sur la scène 3D, elle s'arrête à la 8e étape avec une erreur de syntaxe. Le fichier a été corrigé ensuite, hors benchmark, et le rendu reste bloqué dans un coin du canvas.

## Faux positif du validateur

Le navigateur simulé comptait les draw calls. Beaucoup d'appels et zéro exception donnaient « réussi », sans jamais examiner les pixels. Deux scènes vides sont donc passées au vert.

Depuis, un rendu n'est validé qu'après une capture dans un vrai navigateur.

## Limites

Un seul run par modèle et par prompt : un autre seed pourrait donner mieux. Nous n'avons pas débogué chaque scène vide.
