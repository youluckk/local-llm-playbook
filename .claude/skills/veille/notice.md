# Tenir les nouvelles du Journal

```bash
export OPENROUTER_API_KEY=...                  # clé gratuite : https://openrouter.ai/settings/keys
python3 scripts/veille.py collect              # lit les sources, trie, résume en français et en anglais
python3 scripts/veille.py review               # vous publiez, modifiez ou écartez chaque entrée
python3 scripts/veille.py add <url> --note "ce que dit le lien"   # un lien vu sur X, Threads ou Instagram
```

Rien ne paraît sans votre accord. Les modèles gratuits d'OpenRouter sont limités à 50 requêtes par jour ; une collecte en demande environ une pour 8 entrées. Pour utiliser un modèle de votre PC à la place :

```bash
VEILLE_API=http://127.0.0.1:11434/v1 VEILLE_MODEL=qwen3.5:9b VEILLE_LOT=3 python3 scripts/veille.py collect
```

X, Threads, Instagram et Reddit bloquent la lecture automatique. Avec Claude Code, `/veille` et `/nouveau-test` guident ces étapes.

## Valider depuis Discord

Le bot envoie chaque nouvelle dans un salon privé. Vous répondez par une réaction : ✅ publier, ⭐ publier à la une, ❌ écarter. Seules vos réactions comptent.

1. Sur le [portail développeur](https://discord.com/developers/applications), créez une application. Dans « Bot », générez un jeton et copiez-le.
2. Invitez le bot sur votre serveur en remplaçant `ID` par l'identifiant de l'application : `https://discord.com/oauth2/authorize?client_id=ID&scope=bot&permissions=85056`. Il pourra voir les salons, écrire, intégrer des liens, réagir et lire l'historique, rien d'autre.
3. Créez un salon privé et ajoutez-y le bot.
4. Dans Discord, activez Paramètres, Avancés, « Mode développeur ». Un clic droit sur le salon, puis sur votre nom, permet de copier leur identifiant.
5. Écrivez le tout dans `results/veille/.env`, que git ignore, puis réservez-vous sa lecture avec `chmod 600 results/veille/.env` :

```bash
OPENROUTER_API_KEY=...
DISCORD_BOT_TOKEN=...
DISCORD_CHANNEL_ID=...
DISCORD_USER_ID=...
```

`python3 scripts/veille.py discord` envoie les brouillons et relit vos réponses, puis s'arrête. Pour que tout se fasse seul, ajoutez ces lignes avec `crontab -e` sur la machine qui garde le repo :

```cron
0 7 * * *    cd /chemin/du/repo && python3 scripts/veille.py collect --days 2
*/5 * * * *  cd /chemin/du/repo && python3 scripts/veille.py discord --puis "SITE_URL=https://exemple.org SITE_BASE=/ npm --prefix site run build"
```

`--puis` ne lance sa commande qu'après une publication, et recommence au passage suivant si elle échoue. Ajoutez-y `&& rsync ...` si le site est servi par une autre machine. Pour corriger un texte, utilisez `review`, option `m` : la version modifiée repart sur Discord et demande un nouvel accord.
