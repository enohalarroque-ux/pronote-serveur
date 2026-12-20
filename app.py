import datetime, json, os, uuid
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import pronotepy

app = Flask(__name__)
CORS(app)

DEMO = {
    "url": "https://demo.index-education.net/pronote/eleve.html",
    "username": "demonstration",
    "password": "pronotevs",
}

@app.get("/")
def accueil():
    if os.path.exists("index.html"):
        return send_file("index.html")
    return "Serveur OK"

def lire_notes(client):
    out = []
    for p in client.periods:
        for g in p.grades:
            out.append({"periode": p.name, "matiere": g.subject.name,
                        "note": g.grade, "sur": g.out_of,
                        "coef": getattr(g, "coefficient", 1)})
    return out

def lire_devoirs(client):
    return [{"matiere": h.subject.name, "texte": h.description,
             "date": str(h.date), "fait": bool(getattr(h, "done", False))}
            for h in client.homework(datetime.date.today())]

# Tests avec le compte de démonstration
@app.get("/api/demo/notes")
def demo_notes():
    c = pronotepy.Client(DEMO["url"], username=DEMO["username"], password=DEMO["password"])
    return jsonify(lire_notes(c))

# Première connexion : code QR + code à 4 chiffres
@app.post("/api/qr-login")
def qr_login():
    d = request.get_json(force=True)
    try:
        qr = d["qr"]
        if isinstance(qr, str):
            qr = json.loads(qr)
        client = pronotepy.Client.qrcode_login(qr, str(d["pin"]), uuid.uuid4().hex)
        if not client.logged_in:
            raise ValueError("connexion refusée")
        return jsonify(credentials=client.export_credentials())
    except Exception as e:
        return jsonify(erreur=f"{type(e).__name__}: {e}"), 400

# Ensuite : lecture des données avec le jeton (qui change à chaque connexion)
@app.post("/api/data")
def data():
    d = request.get_json(force=True)
    try:
        client = pronotepy.Client.token_login(**d["credentials"])
        if not client.logged_in:
            raise ValueError("session expirée")
    except Exception as e:
        return jsonify(erreur=f"{type(e).__name__}: {e}"), 401
    creds = client.export_credentials()
    notes, devoirs, nom = [], [], ""
    try: nom = client.info.name
    except Exception: pass
    try: notes = lire_notes(client)
    except Exception: pass
    try: devoirs = lire_devoirs(client)
    except Exception: pass
    return jsonify(credentials=creds, nom=nom, notes=notes, devoirs=devoirs)
