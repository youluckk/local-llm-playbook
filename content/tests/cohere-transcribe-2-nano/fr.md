## À quoi il sert

Il transforme la voix en texte : dicter un message, transcrire une réunion ou une note vocale, sans rien envoyer en ligne. Il connaît 14 langues, dont le français. Le plus simple est de l'utiliser dans [Handy](https://handy.computer), une application libre qui écrit ce que vous dites là où se trouve votre curseur.

Nous l'avons comparé à Whisper Turbo, le modèle d'OpenAI que la plupart des applications proposent. Même moteur, même niveau de compression, mêmes enregistrements.

## Ce qu'on a vu

La mesure habituelle est le taux de mots faux : les mots erronés, oubliés ou ajoutés, pour 100 mots prononcés. Plus il est bas, mieux c'est.

- **Phrases lues** (676 enregistrements, près de deux heures) : 4,73 % pour Cohere, 5,55 % pour Whisper.
- **Débats au Parlement européen** (566 extraits, plus d'une heure et demie) : 8,32 % contre 9,77 %. L'écart va dans le même sens sur les deux tests, et il dépasse la marge d'erreur.
- **Sans carte graphique**, trois minutes d'audio prennent 3,4 secondes, contre 14,8 pour Whisper. Sur une phrase de dix secondes, c'est 0,2 seconde contre 1,9.
- **Avec la carte graphique**, les deux sont quasi instantanés : 0,5 seconde contre 1,1 pour les mêmes trois minutes.
- Dans 5 extraits de débats, Whisper remplace la phrase par « ... » ou quelques mots, souvent « Merci. », alors que Cohere la transcrit. L'inverse n'arrive jamais.

## Les pièges

- **Un son totalement vide le fait délirer.** Avec 30 secondes de silence parfait, comme un micro coupé, il répète « Et puis, on va aller voir ce que ça donne » jusqu'à sa limite. Whisper invente aussi, en plus court : « Sous-titrage Société Radio-Canada ». Avec un léger souffle, comme celui d'un vrai micro, Cohere n'écrit rien.
- Il note les « euh » et les répétitions. Son mode « clean » les retire, si l'application le propose.
- Il écrit parfois les nombres en lettres : « l'an quatre cents » au lieu de « l'an 400 ».
- Les noms propres rares restent faux chez les deux.
- 14 langues seulement, contre une centaine pour Whisper.

## Limites du test

- Les transcriptions officielles des débats sont parfois arrangées, et quelques-unes ne correspondent pas à l'enregistrement. Les deux taux sont donc trop élevés, mais les deux modèles sont jugés sur les mêmes extraits.
- Nous avons écarté un troisième jeu, des appels téléphoniques, car ses transcriptions de référence étaient trop souvent fausses. Les deux modèles y étaient proches.
- Nous n'avons testé ni les accents régionaux, ni le bruit de fond, ni plusieurs personnes qui parlent en même temps.
- La vitesse sur processeur dépend beaucoup de la version du moteur. La nôtre utilise un code adapté au Ryzen 9 7900X, sur 12 fils d'exécution.
