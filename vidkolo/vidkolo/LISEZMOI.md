# Vidkolo

1. Installer Python 3.10+, FFmpeg (ffmpeg.org) et Node.js ou Deno (utile pour YouTube).
2. Dans ce dossier : `pip install -r requirements.txt`
3. Lancer : `python app.py`
4. Ouvrir http://127.0.0.1:5000

Si un site cesse de fonctionner : `pip install -U yt-dlp`

Usage local. Avant une mise en ligne : serveur de production (gunicorn), limite de requêtes par visiteur,
et respect des droits d'auteur et des conditions des plateformes.
