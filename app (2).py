import datetime, json, os, uuid
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import pronotepy

app = Flask(__name__)
CORS(app)

DEMO = {"url": "https://demo.index-education.net/pronote/eleve.html",
        "username": "demonstration", "password": "pronotevs"}

def txt(x):
    return None if x is None else str(x)

@app.get("/")
def accueil():
    if os.path.exists("index.html"):
        return send_file("index.html")
    return "Serveur OK"

def lire_periodes(client):
    out = []
    for p in client.periods:
        moyennes = []
        try:
            for a in p.averages:
                moyennes.append({"matiere": a.subject.name,
                                 "moy": txt(getattr(a, "student", None)),
                                 "classe": txt(getattr(a, "class_average", None))})
        except Exception:
            pass
        notes = []
        try:
            for g in p.grades:
                notes.append({"matiere": g.subject.name, "note": txt(g.grade), "sur": txt(g.out_of),
                              "coef": txt(getattr(g, "coefficient", "1")), "date": str(g.date),
                              "classe": txt(getattr(g, "average", None)),
                              "min": txt(getattr(g, "min", None)), "max": txt(getattr(g, "max", None)),
                              "com": getattr(g, "comment", "") or "",
                              "bonus": bool(getattr(g, "is_bonus", False)),
                              "opt": bool(getattr(g, "is_optionnal", False))})
        except Exception:
            pass
        moy = classe = None
        try: moy = txt(p.overall_average)
        except Exception: pass
        try: classe = txt(p.class_overall_average)
        except Exception: pass
        out.append({"nom": p.name, "debut": str(p.start), "fin": str(p.end),
                    "moy": moy, "classe": classe, "matieres": moyennes, "notes": notes})
    return out

def lire_edt(client):
    auj = datetime.date.today()
    lundi = auj - datetime.timedelta(days=auj.weekday())
    out, erreurs = [], []
    for w in range(-3, 6):
        d0 = lundi + datetime.timedelta(days=7 * w)
        d1 = d0 + datetime.timedelta(days=6)
        try:
            for l in client.lessons(d0, d1):
                try:
                    out.append({"matiere": l.subject.name if l.subject else "Cours",
                                "debut": l.start.isoformat(), "fin": l.end.isoformat(),
                                "salle": l.classroom or "", "prof": l.teacher_name or "",
                                "annule": bool(l.canceled)})
                except Exception:
                    pass
        except Exception as e:
            erreurs.append(f"{d0}: {type(e).__name__}: {e}")
    return sorted(out, key=lambda x: x["debut"]), erreurs

def lire_devoirs(client):
    return [{"matiere": h.subject.name, "texte": h.description,
             "date": str(h.date), "fait": bool(getattr(h, "done", False))}
            for h in client.homework(datetime.date.today())]

@app.get("/api/demo/notes")
def demo_notes():
    c = pronotepy.Client(DEMO["url"], username=DEMO["username"], password=DEMO["password"])
    return jsonify(lire_periodes(c))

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
    nom, periodes, edt, edt_err, devoirs = "", [], [], [], []
    try: nom = client.info.name
    except Exception: pass
    try: periodes = lire_periodes(client)
    except Exception: pass
    try: edt, edt_err = lire_edt(client)
    except Exception as e: edt_err = [f"{type(e).__name__}: {e}"]
    try: devoirs = lire_devoirs(client)
    except Exception: pass
    return jsonify(credentials=creds, nom=nom, periodes=periodes, edt=edt, edt_err=edt_err, devoirs=devoirs)
