import os, re, shutil, tempfile
from urllib.parse import urlparse
from flask import Flask, request, jsonify, render_template, send_file, after_this_request
import yt_dlp

app = Flask(__name__)

# Seuls ces sites sont acceptés (évite qu'on utilise le serveur pour viser d'autres adresses)
SITES = ("youtube.com", "youtu.be", "facebook.com", "fb.watch", "instagram.com",
         "tiktok.com", "twitter.com", "x.com", "vimeo.com", "dailymotion.com",
         "dai.ly", "soundcloud.com")
# Moteurs JavaScript que yt-dlp peut utiliser pour YouTube (Node n'est pas activé par défaut)
BASE = {"quiet": True, "noplaylist": True, "js_runtimes": {"deno": {}, "node": {}}}
FORMATS = {"1080", "720", "480", "360", "mp3", "m4a"}

def lien_valide(url):
    p = urlparse(url)
    hote = (p.hostname or "").lower()
    return p.scheme in ("http", "https") and any(hote == s or hote.endswith("." + s) for s in SITES)

@app.get("/")
def accueil():
    return render_template("index.html")

@app.post("/api/info")
def info():
    url = (request.get_json(silent=True) or {}).get("url", "").strip()
    if not lien_valide(url):
        return jsonify(erreur="Lien non reconnu. Collez un lien YouTube, Facebook, TikTok, Instagram, X, Vimeo, Dailymotion ou SoundCloud."), 400
    try:
        with yt_dlp.YoutubeDL(dict(BASE)) as y:
            d = y.extract_info(url, download=False)
    except Exception:
        return jsonify(erreur="Impossible de lire ce lien (vidéo privée, supprimée ou site qui bloque)."), 422
    hauteurs = [f["height"] for f in d.get("formats", []) if f.get("height") and f.get("vcodec") != "none"]
    qualites = [q for q in (1080, 720, 480, 360) if hauteurs and max(hauteurs) >= q]
    if hauteurs and not qualites:
        qualites = [360]
    return jsonify(titre=d.get("title"), image=d.get("thumbnail"), duree=d.get("duration"),
                   site=d.get("extractor_key"), id=d.get("id"), qualites=qualites)

@app.get("/api/telecharger")
def telecharger():
    url, fmt = request.args.get("url", "").strip(), request.args.get("format", "")
    if not lien_valide(url) or fmt not in FORMATS:
        return "Demande invalide", 400
    dossier = tempfile.mkdtemp()
    if not shutil.which("ffmpeg"):
        shutil.rmtree(dossier, ignore_errors=True)
        return "FFmpeg est introuvable. Installez-le puis rouvrez le terminal.", 500
    opts = {**BASE, "max_filesize": 500 * 1024 * 1024,
            "outtmpl": os.path.join(dossier, "%(title).80s.%(ext)s")}
    if fmt in ("mp3", "m4a"):
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": fmt}]
    else:
        opts["format"] = f"bv*[height<={fmt}]+ba/b[height<={fmt}]/b"
        opts["format_sort"] = ["vcodec:h264", "acodec:aac"]
        opts["merge_output_format"] = "mp4"
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            y.download([url])
        fichiers = [f for f in os.listdir(dossier) if not f.endswith(".part")]
        chemin = os.path.join(dossier, fichiers[0])
    except Exception as e:
        app.logger.exception("Échec du téléchargement")
        shutil.rmtree(dossier, ignore_errors=True)
        return f"Le téléchargement a échoué : {e}", 422, {"Content-Type": "text/plain; charset=utf-8"}
    reponse = send_file(chemin, as_attachment=True)
    reponse.call_on_close(lambda: shutil.rmtree(dossier, ignore_errors=True))
    return reponse

if __name__ == "__main__":
    app.run(port=5000)
