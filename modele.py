# modele.py · MIA 506, journée 1 · votre code des étapes 1 à 9, rassemblé par la page du cours.
# Le service app.py importe ce fichier : il lit les données, entraîne le modèle et définit predire().

# ---------------- étape 1 ----------------
import pandas as pd

df = pd.read_csv("jappo_transactions.csv", parse_dates=["date_heure"])
print(df.shape[0], "opérations,", df.shape[1], "colonnes")
df.head(8)

# ---------------- étape 2 ----------------
nb_fraudes = (df["fraude"] == 1).sum()    
# le nombre d'opérations dont la colonne fraude vaut 1
# taux_fraude = nb_fraudes/(df["fraude"]).sum()
taux_fraude = 100*(df["fraude"]).mean()         
# la part des fraudes, en % (par exemple 2.5)
print(nb_fraudes, "fraudes, soit", taux_fraude, "% des opérations")


nb_fraude_envoie = ((df["fraude"] == 1) & (df["type_operation"] == "envoi")).sum()
print("envoie fraude",nb_fraude_envoie)

nb_fraude_retrait = ((df["fraude"] == 1) & (df["type_operation"] == "retrait")).sum()
print("retrait fraude",nb_fraude_retrait)

nb_fraude_paiement_marchand = ((df["fraude"] == 1) & (df["type_operation"] == "paiement_marchand")).sum()
print("paiement_marchand fraude",nb_fraude_paiement_marchand)

nb_fraude_depot = ((df["fraude"] == 1) & (df["type_operation"] == "depot")).sum()
print("depot fraude",nb_fraude_depot)

# ---------------- étape 3 ----------------
nb_total=(df["fraude"]).sum() 
nb_fraudes = (df["fraude"] == 1).sum() 
nbr_legit=(df["fraude"] == 0).sum()
nb_nouvel_app_fraude = ((df["fraude"]==1) & (df["nouvel_appareil"]==1)).sum()
nb_nouvel_app_legit = ((df["fraude"]==0) & (df["nouvel_appareil"]==1)).sum()

# en % : parmi les fraudes, la part faite depuis un nouvel appareil
part_appareil_fraude =(nb_nouvel_app_fraude/nb_fraudes)*100  

# en % : la même part parmi les opérations honnêtes
part_appareil_honnete =(nb_nouvel_app_legit/nbr_legit)*100

print(part_appareil_fraude, part_appareil_honnete)

# Explorez ensuite librement. Deux exemples à adapter :
df.groupby("fraude")["montant_fcfa"].mean()
#df.groupby(df["date_heure"].dt.hour)["fraude"].mean()

# ---------------- étape 4 ----------------
# les opérations avant le 25 octobre 2026
train = df[df["date_heure"]<"25/10/2026"] 
# les opérations à partir du 25 octobre 2026   
test = df[df["date_heure"]>="25/10/2026"]    

print(len(train), "opérations pour entraîner,", len(test), "pour tester")

# ---------------- étape 5 ----------------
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

X_train, y_train = preparer(train), train["fraude"]
X_test, y_test = preparer(test), test["fraude"]
print(X_train.shape)
X_train.head()

# ---------------- étape 6 ----------------
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


modele = Pipeline([
    ("scaler", StandardScaler()),
    ("LR",    LogisticRegression(max_iter=3000,class_weight="balanced")),
])
modele.fit(X_train, y_train)
print("Modèle entraîné :", modele)

# ---------------- étape 7 ----------------
from sklearn import metrics

SEUIL = 0.5

# la probabilité de fraude de chaque opération de test
proba = modele.predict_proba(X_test)[:, 1]  
y_pred = (proba >= 0.5).astype(int)   

#print((proba>= SEUIL).sum())

# fraudes dont la probabilité atteint le seuil
fraudes_bloquees = ((proba>= SEUIL) & (y_test==1)).sum() 

# fraudes sous le seuil     
fraudes_passees = ((proba< SEUIL) & (y_test==1)).sum() 

# opérations honnêtes dont la probabilité atteint le seuil     
honnetes_bloques = ((proba>= SEUIL) & (y_test==0)).sum()    

print(fraudes_bloquees, "fraudes bloquées,", fraudes_passees, "fraudes passées,", honnetes_bloques, "clients honnêtes bloqués")
print(metrics.classification_report(y_test, y_pred))

# ---------------- étape 8 ----------------
proba = modele.predict_proba(X_test)[:, 1]
lignes = []
for s in [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
    b = proba >= s
    lignes.append({"seuil": s,
                   "fraudes_bloquees": int((b & (y_test == 1)).sum()),
                   "honnetes_bloques": int((b & (y_test == 0)).sum())})
print(pd.DataFrame(lignes).to_string(index=False))

SEUIL_FINAL = 0.9      # votre seuil : au plus 100 clients honnêtes bloqués

# ---------------- étape 9 ----------------
VARIABLES_BRUTES = ["date_heure", "type_operation", "montant_fcfa", "solde_avant_fcfa",
"anciennete_compte_jours", "nb_operations_24h", "nouveau_beneficiaire", "nouvel_appareil"]


TYPES_OPERATION_AUTORISES = {"envoi", "paiement_marchand", "retrait", "depot"}

def predire(operation):
    manquants = [c for c in VARIABLES_BRUTES if c not in operation]
    if manquants:
        return {"erreur": "champs manquants : " + ", ".join(manquants)}
    
    type_op = operation["type_operation"]
    if type_op not in TYPES_OPERATION_AUTORISES:
        return {"erreur": f"type_operation invalide : {type_op}"}
    p = float(modele.predict_proba(preparer(pd.DataFrame([operation])))[0, 1])
    return {"probabilite_fraude": round(p, 3), "decision": "bloquer" if p >= SEUIL_FINAL else "accepter"}

# Une opération suspecte : 03h12, nouvel appareil, nouveau bénéficiaire, presque tout le solde
suspecte = {"date_heure": "2026-11-20 03:12:00", "type_operation": "envoi", "montant_fcfa": 180000,
"solde_avant_fcfa": 185000, "anciennete_compte_jours": 900, "nb_operations_24h": 6,
"nouveau_beneficiaire": 1, "nouvel_appareil": 1}
# Une opération ordinaire : un paiement chez un commerçant en fin de matinée
ordinaire = {"date_heure": "2026-11-20 11:40:00", "type_operation": "paiement_marchand", "montant_fcfa": 3500,
"solde_avant_fcfa": 42000, "anciennete_compte_jours": 650, "nb_operations_24h": 2,
"nouveau_beneficiaire": 0, "nouvel_appareil": 0}

print(predire(suspecte))
print(predire(ordinaire))

# Vos tests (au moins trois) :
assert predire(suspecte)["decision"] == "bloquer"
assert predire(ordinaire)["decision"] == "accepter"
assert "erreur" in predire({"type_operation": "envoi"}) # sept champs manquent
assert "date_heure" in predire({"type_operation": "envoi"})["erreur"] # et le message les nomme
assert 0 <= predire(suspecte)["probabilite_fraude"] <= 1
assert predire(dict(ordinaire, solde_avant_fcfa=0))["decision"] in ("bloquer", "accepter") # un solde de zéro ne plante pas
assert predire(dict(suspecte, montant_fcfa=10_000_000))["decision"] == "bloquer" # un montant énorme reste bloqué
print("Tous les tests passent.")
