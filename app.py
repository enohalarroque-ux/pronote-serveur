import datetime
from flask import Flask, jsonify, request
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
    return "Serveur OK"

def connecter(d):
    client = pronotepy.Client(d["url"], username=d["username"], password=d["password"])
    if not client.logged_in:
        raise ValueError("connexion refusée")
    return client

def lire_notes(client):
    out = []
    for p in client.periods:
        for g in p.grades:
            out.append({"periode": p.name, "matiere": g.subject.name,
                        "note": g.grade, "sur": g.out_of})
    return out

def lire_devoirs(client):
    return [{"matiere": h.subject.name, "texte": h.description, "date": str(h.date)}
            for h in client.homework(datetime.date.today())]

# Pour tester dans le navigateur avec le compte de démonstration
@app.get("/api/demo/notes")
def demo_notes():
    return jsonify(lire_notes(connecter(DEMO)))

@app.get("/api/demo/devoirs")
def demo_devoirs():
    return jsonify(lire_devoirs(connecter(DEMO)))

# Pour un vrai compte (identifiants envoyés par le site, jamais enregistrés)
@app.post("/api/notes")
def notes():
    try:
        return jsonify(lire_notes(connecter(request.get_json(force=True))))
    except Exception:
        return jsonify(erreur="Connexion impossible"), 401

@app.post("/api/devoirs")
def devoirs():
    try:
        return jsonify(lire_devoirs(connecter(request.get_json(force=True))))
    except Exception:
        return jsonify(erreur="Connexion impossible"), 401
