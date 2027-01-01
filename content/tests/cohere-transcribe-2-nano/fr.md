## Objectif

Choisir un modèle de reconnaissance vocale (ASR) local pour la dictée en français, et le comparer à Whisper large-v3-turbo, le choix par défaut de la plupart des applications.

## Stack

- **Modèles** : Cohere Transcribe 2 Nano et Whisper large-v3-turbo, tous deux en `Q8_0`.
- **Moteur** : transcribe.cpp v0.6.0, en CUDA et en CPU sur 12 threads.
- **Application** : [Handy](https://handy.computer), libre, qui insère la transcription à l'emplacement du curseur.

## Protocole

- **Métrique** : le WER (word error rate), soit les mots substitués, omis ou insérés pour 100 mots de référence. Plus il est bas, mieux c'est.
- **Datasets** : FLEURS `fr_fr`, 676 phrases lues, près de deux heures. VoxPopuli `fr`, 566 extraits de débats au Parlement européen, plus d'une heure et demie.
- **Normalisation** : minuscules, sans ponctuation, accents et chiffres conservés.

## Résultats

- **FLEURS** : 4,73 % de WER pour Cohere, 5,55 % pour Whisper.
- **VoxPopuli** : 8,32 % contre 9,77 %. L'écart va dans le même sens sur les deux datasets et reste significatif à 95 %.
- **CPU** : 3,4 secondes pour trois minutes d'audio, contre 14,8 pour Whisper. Pour une phrase de dix secondes, 0,2 seconde contre 1,9.
- **GPU** : 0,5 seconde contre 1,1 pour les mêmes trois minutes.
- **Segments perdus** : dans 5 extraits de VoxPopuli, Whisper rend « ... » ou quelques mots là où Cohere transcrit la phrase. L'inverse n'arrive jamais.

## Points d'attention

- **Hallucinations sur silence** : avec 30 secondes de silence numérique, comme un micro coupé, Cohere répète « Et puis, on va aller voir ce que ça donne » jusqu'à sa limite de tokens. Whisper hallucine aussi, en plus court : « Sous-titrage Société Radio-Canada ». Avec un léger bruit de fond, Cohere ne renvoie rien. Filtrez les silences en amont.
- **Disfluences** : il transcrit les « euh » et les répétitions. Son mode « clean » les retire, si l'application l'expose.
- **Nombres** : parfois écrits en toutes lettres, « l'an quatre cents » au lieu de « l'an 400 ».
- **Noms propres rares** : mal transcrits par les deux modèles.
- **Langues** : 14 seulement, contre une centaine pour Whisper.

## Limites

- Les références de VoxPopuli sont parfois éditées ou désalignées. Les deux WER sont donc surestimés, mais sur les mêmes extraits.
- Un troisième dataset d'appels téléphoniques a été écarté, car ses références étaient trop souvent fausses. Les deux modèles y étaient proches.
- Ni accents régionaux, ni bruit de fond, ni locuteurs simultanés dans ce benchmark.
- La latence CPU dépend beaucoup du build. Le nôtre exploite les instructions du Ryzen 9 7900X.
