# Mots de Pouvoir

Un petit jeu de tir néon qui se joue **à la voix**. Des ennemis foncent sur ton bouclier, chacun avec un mot au-dessus de la tête : prononce ce mot et ton vaisseau le pulvérise.

La reconnaissance vocale tourne **100 % hors ligne** avec [faster-whisper](https://github.com/SYSTRAN/faster-whisper). Aucune clé API ni connexion n'est nécessaire, sauf pour télécharger le modèle au premier lancement.

## Règles

- **Dis le mot** au-dessus d'un ennemi pour le détruire, ou tape-le puis appuie sur Entrée.
- **Combo** : enchaîne les ennemis pour multiplier tes points (jusqu'à x5).
- **TONNERRE** : remplis la jauge puis dis « tonnerre » pour détruire tout l'écran.
- **Boss** toutes les 5 vagues, protégé par plusieurs mots.
- 3 vies : chaque ennemi qui touche le bouclier en retire une.

## Lancer le jeu

### Windows

Double-clique sur `lancer.bat`. La première fois, il crée un environnement Python et installe les dépendances, ce qui prend quelques minutes.

### Manuellement

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
python jeu.py
```

Il faut Python 3.9 ou plus récent et un micro.

### Options

| Commande | Effet |
|---|---|
| `python jeu.py --modele=tiny` | IA plus rapide mais moins précise |
| `python jeu.py --modele=small` | IA plus précise mais plus lente |
| `python jeu.py --sans-voix` | Clavier seulement |

Le modèle par défaut est `base`, un bon compromis sur un processeur sans carte graphique. Le premier lancement le télécharge (environ 150 Mo).

## Touches

| Touche | Action |
|---|---|
| Entrée | Valider le mot tapé ; démarrer depuis le menu |
| Échap | Pause, ou quitter depuis le menu |
| F11 | Plein écran |

## Réglages

- `voix.py` → `SENSIBILITE` : mets une valeur plus basse si le jeu ne t'entend pas, plus haute s'il réagit au bruit de la pièce.
- `jeu.py` → `MODELE_VOIX`, `CHARGE_MAX`, `DUREE_COMBO`.
- `mots.py` : les listes de mots par niveau de difficulté.

Utilise un casque, sinon le micro risque de capter les explosions du jeu.

## Fichiers

| Fichier | Rôle |
|---|---|
| `jeu.py` | Boucle de jeu, scènes, ennemis, vagues, interface |
| `voix.py` | Écoute du micro et transcription Whisper en arrière-plan |
| `mots.py` | Listes de mots et comparaison tolérante aux erreurs |
| `rendu.py` | Lueurs néon, textes, étoiles, particules |
| `sons.py` | Effets sonores générés par calcul (aucun fichier audio) |
