## Objectif

Cartographier les points forts et les modes d'échec d'un modèle text-to-image local, avant de l'utiliser dans [un pipeline de génération de sites](test:usine-a-sites).

## Stack

- **Modèle** : FLUX.2 Klein 4B en fp8, sous licence Apache 2.0, téléchargeable sans compte.
- **Encodeur de texte** : Qwen3 4B en fp8. Avec le VAE, 9,3 Go de fichiers en tout.
- **Moteur** : ComfyUI v0.46.0.
- **Sampling** : 4 steps, sampler `euler`, scheduler `simple`, CFG 1.

## Protocole

- **Dix prompts, trois seeds chacun**, en 1024 × 1024. Chaque prompt cible une difficulté connue : texte, mains, comptage, relations spatiales, transparence.
- **Neuf images en plus**, en 512, 768 et 1536 pixels de côté, pour la latence.
- **Évaluation** : visuelle, image par image.

## Résultats

- **Latence** : 2,7 secondes par image en 1024 × 1024, 11 secondes pour la première, chargement du modèle compris.
- **3 sur 3** : renard, théière en verre, linogravure, rue sous la pluie, relations spatiales.
- **0 sur 3** : rendu de texte et comptage d'objets.
- **Partiel** : une image de mains sur trois en contient une de trop. La galette de sarrasin est presque noire. Le schéma du cycle de l'eau est propre mais faux.

## Ce qu'on retient

- **Composer le texte en post-traitement**, en CSS ou dans un éditeur d'image. Ou passer à [Z-Image Turbo](test:z-image-turbo), qui l'écrit correctement mais cinq fois plus lentement.
- **Générer plusieurs seeds et trier.** À moins de trois secondes l'image, c'est plus rapide que d'affiner le prompt.
- **Contrôler les détails** avant publication, surtout les mains et les enseignes.

## Limites

- Trois seeds par prompt ne donnent pas un taux d'échec fiable.
- Prompts en anglais uniquement. L'édition d'image n'a pas été testée.
- Pic de VRAM à 11,5 Go sur 12. Aucun essai sur une carte plus petite.
