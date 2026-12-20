const express = require("express");
const cors = require("cors");
const app = express();
app.use(cors());
app.use(express.json());

app.get("/", (req, res) => res.send("Serveur OK"));

// Données de test pour l’instant. Pawnote sera branché ici ensuite.
app.get("/api/notes", (req, res) => res.json([
  { matiere: "Maths", titre: "Contrôle", note: 15.5, coef: 1 }
]));

app.listen(process.env.PORT || 3000, "0.0.0.0", () => console.log("Serveur lancé"));
