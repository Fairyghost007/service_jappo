# modele.py · MIA 506, journée 2 · votre preparer() (étape 2) et votre predire_v2() (étape 6), rassemblés par la page du cours.
# Le service app.py (version 2) importe ce fichier : il charge l’artefact marqué production dans registre.json et répond. Il n’entraîne rien.

# ---------------- preparer() ----------------
# Votre code de la journée 1, retrouvé sur cet ordinateur. Relisez-le.
def preparer(d):
    d = d.copy()
    d["date_heure"] = pd.to_datetime(d["date_heure"])     # sur le serveur, la date arrive comme un texte
    X = pd.DataFrame(index=d.index)
    X["montant_fcfa"] = d["montant_fcfa"]
    X["nouvel_appareil"] = d["nouvel_appareil"]
    # Ajoutez ici au moins trois variables.
    X["solde_avant_fcfa"] = d["solde_avant_fcfa"]
    X["anciennete_compte_jours"] = d["anciennete_compte_jours"]
    X["nb_operations_24h"] = d["nb_operations_24h"]
    X["nouveau_beneficiaire"] = d["nouveau_beneficiaire"]

    return X

# ---------------- le chargement et predire_v2() ----------------
import json, joblib
import pandas as pd

VARIABLES_BRUTES = ["date_heure", "type_operation", "montant_fcfa", "solde_avant_fcfa",
                    "anciennete_compte_jours", "nb_operations_24h", "nouveau_beneficiaire", "nouvel_appareil"]

def charger_production(chemin_registre="registre.json"):
    """Lit le registre, trouve l'entrée en production, charge et rend l'artefact (le dictionnaire enregistré)."""
    with open(chemin_registre) as f:
        registre = json.load(f)
    # l'entrée dont le stade est "production"
    entree = next((e for e in registre if e["stade"] == "production"), None)                  
    return joblib.load(entree["fichier"])

ART = charger_production()

def predire_v2(operation):
    manquants = [c for c in VARIABLES_BRUTES if c not in operation]
    if manquants:
        return {"erreur": "champs manquants : " + ", ".join(manquants), "version": ART["version"]}
    X = preparer(pd.DataFrame([operation]))
    if list(X.columns) != ART["variables"]:
        # {"erreur": "variables inattendues : …", "version": …} : le modèle ne doit jamais recevoir d'autres colonnes
        return {"erreur": "variables inattendues : " + ", ".join(X.columns)
                          + " (attendu : " + ", ".join(ART["variables"]) + ")",
                "version": ART["version"]}                 
    # la probabilité de fraude, en float, avec le modèle de l'artefact   
    p = float(ART["modele"].predict_proba(X)[0, 1])                     
    return {"probabilite_fraude": round(p, 3),
            # "bloquer" si p atteint le seuil DE L'ARTEFACT, sinon "accepter"
            "decision": "bloquer" if p >= ART["seuil"] else "accepter",       
            "version": ART["version"]}

suspecte = {"date_heure": "2026-11-20 03:12:00", "type_operation": "envoi", "montant_fcfa": 180000,
            "solde_avant_fcfa": 185000, "anciennete_compte_jours": 900, "nb_operations_24h": 6,
            "nouveau_beneficiaire": 1, "nouvel_appareil": 1}
ordinaire = {"date_heure": "2026-11-20 11:40:00", "type_operation": "paiement_marchand", "montant_fcfa": 3500,
             "solde_avant_fcfa": 42000, "anciennete_compte_jours": 650, "nb_operations_24h": 2,
             "nouveau_beneficiaire": 0, "nouvel_appareil": 0}
print(predire_v2(suspecte))
print(predire_v2(ordinaire))
assert predire_v2(suspecte)["decision"] == "bloquer"
assert predire_v2(ordinaire)["decision"] == "accepter"
assert "erreur" in predire_v2({"type_operation": "envoi"})
assert predire_v2(suspecte)["version"] == ART["version"]
print("Tous les tests passent · version servie :", ART["version"])
