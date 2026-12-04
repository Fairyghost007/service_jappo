"""Calcule les indicateurs et publie les changements d’état des alertes."""
import argparse
import json
import math
from statistics import median
import time

from stockage import actualiser_alertes, lire_evenements

ORIGINES = ("api", "reference", "incident", "derive")
FENETRE = 40
MINIMUM = 20


def mesurer(evenements):
    n = len(evenements)
    durees = sorted(e["duree_ms"] for e in evenements)
    montants = [e["montant_fcfa"] for e in evenements
                if e["code_http"] == 200 and e["montant_fcfa"] is not None]
    return {
        "appels": n,
        "refus": sum(e["code_http"] == 422 for e in evenements),
        "erreurs_pct": 100 * sum(e["code_http"] >= 500 for e in evenements) / n if n else 0,
        "p95_ms": durees[math.ceil(0.95 * n) - 1] if n else None,
        "montants": len(montants),
        "mediane_fcfa": median(montants) if montants else None,
        "blocages": sum(e["decision"] == "bloquer" for e in evenements),
    }


def evaluer(courant, reference):
    alertes = {}
    if courant["appels"] >= MINIMUM:
        alertes["erreurs_5xx"] = (courant["erreurs_pct"] >= 10, courant["erreurs_pct"])
        alertes["p95_ms"] = (courant["p95_ms"] >= 250, courant["p95_ms"])
    if courant["montants"] >= MINIMUM and reference["montants"] >= MINIMUM and reference["mediane_fcfa"]:
        variation = 100 * (courant["mediane_fcfa"] / reference["mediane_fcfa"] - 1)
        alertes["derive_montant_pct"] = (abs(variation) >= 20, variation)
    return alertes


def analyser(origine):
    courant = mesurer(lire_evenements(origine)[-FENETRE:])
    reference = mesurer(lire_evenements("reference")[-FENETRE:])
    return courant, reference, evaluer(courant, reference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origine", choices=ORIGINES)
    parser.add_argument("--toutes-les", type=int, metavar="SECONDES")
    args = parser.parse_args()
    if args.toutes_les is not None and args.toutes_les < 5:
        parser.error("Choisissez au moins 5 secondes.")
    while True:
        try:
            courant, reference, alertes = analyser(args.origine)
            actualiser_alertes(args.origine, alertes)
            print(json.dumps({"mesures": courant, "reference": reference, "alertes": alertes}, ensure_ascii=False), flush=True)
        except KeyboardInterrupt:
            return
        except Exception:
            if args.toutes_les is None:
                raise SystemExit("Lecture ou écriture de la surveillance impossible. Vérifiez votre connexion et le schéma.")
            print("La surveillance attend que PostgreSQL réponde de nouveau.", flush=True)
        if args.toutes_les is None:
            break
        time.sleep(args.toutes_les)


if __name__ == "__main__":
    main()
