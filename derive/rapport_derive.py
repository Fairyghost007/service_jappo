"""Compare une semaine de novembre à octobre avec Evidently et écrit un rapport HTML.

    python rapport_derive.py 3      -> rapport_semaine_3.html
"""
import re
import sys

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

COLONNES = ["type_operation", "montant_fcfa", "solde_avant_fcfa", "anciennete_compte_jours",
            "nb_operations_24h", "nouveau_beneficiaire", "nouvel_appareil"]


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in "12345":
        raise SystemExit("Donnez le numéro de la semaine, de 1 à 5. Exemple : python rapport_derive.py 3")
    semaine = int(sys.argv[1])
    octobre = pd.read_csv("jappo_transactions.csv", parse_dates=["date_heure"])
    novembre = pd.read_csv("jappo_novembre.csv", parse_dates=["date_heure"])
    novembre["semaine"] = (novembre["date_heure"] - pd.Timestamp("2026-11-01")).dt.days // 7 + 1
    courant = novembre[novembre["semaine"] == semaine]

    rapport = Report([DataDriftPreset(method="psi")])
    resultat = rapport.run(current_data=courant[COLONNES], reference_data=octobre[COLONNES])
    fichier = f"rapport_semaine_{semaine}.html"
    resultat.save_html(fichier)

    print(f"Semaine {semaine} : {len(courant)} opérations comparées aux {len(octobre)} opérations d'octobre.")
    print("Colonne                      PSI     Lecture (seuil 0,1)")
    for mesure in resultat.dict()["metrics"]:
        nom = re.match(r"ValueDrift\(column=([^,]+),", mesure["metric_name"])
        if nom:
            psi = float(mesure["value"])
            print(f"{nom.group(1):<26} {psi:7.3f}     {'DÉRIVE' if psi >= 0.1 else 'stable'}")
    print(f"Rapport écrit dans {fichier}.")


if __name__ == "__main__":
    main()
