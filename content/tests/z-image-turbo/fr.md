## Objectif

Savoir si Z-Image Turbo corrige les deux échecs systématiques de [FLUX.2 Klein](test:flux2-klein), le texte et le comptage, et à quel prix en latence.

## Stack

- **Modèle** : Z-Image Turbo, 6B, en int8. Licence Apache 2.0, téléchargeable sans compte.
- **Encodeur de texte** : Qwen3 4B en fp8. Avec le VAE, 11,3 Go de fichiers en tout.
- **Moteur** : ComfyUI v0.46.0.
- **Sampling** : 8 steps, sampler `res_multistep`, scheduler `simple`, CFG 1, shift 3.

## Protocole

- **Les dix prompts et les trois seeds** de notre test de FLUX.2 Klein, en 1024 × 1024.
- **Neuf images en plus**, en 512, 768 et 1536 pixels de côté, pour la latence.
- **Évaluation** : visuelle, image par image, avec les mêmes critères.

## Résultats

- **Latence** : 13,7 secondes par image en 1024 × 1024, contre 2,7 pour FLUX.2 Klein. En 512 × 512, 3,9 secondes. En 1536 × 1536, 32,5.
- **Texte** : les mots exacts 3 fois sur 3, contre 0. Un point en trop apparaît sur deux images.
- **Comptage** : juste 2 fois sur 3, contre 0.
- **Mains** : 3 sur 3, contre 2.
- **Aussi 3 sur 3** : renard, théière en verre, relations spatiales, galette de sarrasin.
- **Partiel** : la linogravure ajoute des couleurs non demandées. Une seule rue sur trois reflète des néons. Le schéma du cycle de l'eau a toujours des flèches fausses.

## Ce qu'on retient

- **Pour une affiche, une enseigne ou un nombre précis d'objets**, Z-Image Turbo.
- **Pour générer beaucoup d'images et trier**, FLUX.2 Klein : il en produit cinq pendant que Z-Image en termine une.
- **Pour un schéma**, aucun des deux. Mieux vaut du SVG.

## Limites

- Trois seeds par prompt ne donnent pas un taux d'échec fiable.
- Un seul texte testé, court et en capitales. Prompts en anglais uniquement.
- Les deux modèles n'utilisent pas le même format de poids, int8 ici et fp8 pour FLUX.2 Klein.
- Pic de VRAM à 11,5 Go sur 12. Aucun essai sur une carte plus petite.
