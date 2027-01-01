## À quoi il sert

C'est le modèle à essayer pour du code, de la logique ou de longs documents, si votre PC a 32 Go de RAM et une carte de 12 Go. Mistral le publie en version d'essai (« Preview »), sous le nom de NemoChonk Nano 95B-A7B.

Son fichier pèse 31,7 Go, bien plus que notre carte. Il tourne quand même, pour deux raisons. Il n'utilise que 6,7 milliards de ses 95 milliards de paramètres à chaque mot. Et [Strata](test:strata), le programme qui le lance, garde dans la RAM ce qui ne tient pas sur la carte.

## Ce qu'on a vu

- **Exercices** : 50 réussis sur 50, puis 20 sur 20 sur les quatre plus difficiles. Voir [le même examen pour les autres modèles](test:examen-commun).
- **Vitesse** : 79 tokens par seconde. La version plus compressée, IQ2_XXS, monte à 96,4.
- **Longs documents** : après 70 000 tokens, il écrit encore à 76,6 tokens par seconde. Il a retrouvé l'information cachée à chaque essai.
- **Outils** : 9 demandes réussies sur 10, et trois corrections de fichier sur trois en autonomie. La demande manquée contenait deux actions, et il n'a lancé que la première. Notre test s'arrête là : il aurait peut-être fait la seconde ensuite.

## Quelle version choisir

Nos exercices ne séparent pas IQ2_S et IQ2_XXS : les deux ont tout réussi. Nous conseillons IQ2_S à cause des [mesures de l'institut ISTA](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF), qui a compressé le modèle. Sur DeepSWE, un test de programmation long et difficile, il annonce 70,8 pour l'original, 68,1 pour IQ2_S et 57,5 pour IQ2_XXS.

## Les pièges

- **Il remplit la RAM.** 28 Go étaient libres avant de le lancer. Au plus bas, il en restait 2,8. Fermez vos gros logiciels avant.
- **L'option MTP change peu de chose ici** : 84,8 tokens par seconde au lieu de 79, et un premier démarrage de presque trois minutes. Le modèle propose plusieurs mots d'avance, puis les vérifie.
- **Il refuse un réglage courant.** Si votre application envoie `repeat_penalty`, la demande échoue. Retirez ce réglage.
- **Sa licence lui est propre.** L'usage est libre, sauf pour les entreprises de plus d'un milliard de dollars de revenus et pour celles qui vendent l'accès au modèle. Elles doivent s'entendre avec Mistral.

## Limites du test

- Une seule machine, un seul moteur, et des exercices courts. Un sans-faute veut surtout dire qu'ils étaient trop faciles pour lui.
- Nous n'avons pas testé sa lecture d'images, ni jugé la qualité de ses textes en français.
