"""Insère 40 événements fictifs dans une série d’atelier, sans appeler l’API."""
import argparse

from stockage import INSERT_EVENT, connexion


def lot(origine, reprise=False):
    for index in range(40):
        panne = origine == "incident" and not reprise
        derive = origine == "derive" and not reprise
        montant = (18_000 + (index % 5) * 1_000) * (2 if derive else 1)
        delai = 420 + index if panne else 35 + index % 10
        if panne and index < 12:
            yield origine, 503, delai, None, None, None, "simulation"
            continue
        score = 0.7 if montant >= 40_000 else 0.2
        decision = "bloquer" if score >= 0.6 else "accepter"
        yield origine, 200, delai, montant, score, decision, "simulation"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origine", choices=("reference", "incident", "derive"))
    parser.add_argument("--reprise", action="store_true")
    args = parser.parse_args()
    try:
        with connexion() as db, db.cursor() as cur:
            cur.executemany(INSERT_EVENT, lot(args.origine, args.reprise))
    except Exception:
        raise SystemExit("Le lot n’a pas été enregistré. Vérifiez la connexion et le schéma.")
    print(f"40 événements fictifs enregistrés dans la série {args.origine}.")


if __name__ == "__main__":
    main()
