"""Auditer un CSV puis importer uniquement les opérations conformes."""
import argparse
import csv
from pathlib import Path

from pydantic import ValidationError

from contrat import Operation
from stockage import connexion


def lire_csv(chemin):
    valides, rejets, vus = [], [], set()
    with open(chemin, encoding="utf-8-sig", newline="") as source:
        lecteur = csv.DictReader(source)
        champs = set(Operation.model_fields)
        if not (champs | {"id_transaction"}).issubset(lecteur.fieldnames or []):
            raise ValueError("Ajoutez les huit colonnes du contrat et id_transaction.")
        for numero, ligne in enumerate(lecteur, 2):
            identifiant = (ligne["id_transaction"] or "").strip()
            try:
                if not identifiant:
                    raise ValueError("id_transaction vide")
                if identifiant in vus:
                    raise ValueError("id_transaction en double")
                valeurs = {k: ligne[k] for k in champs}
                for k in Operation.model_fields:
                    if k in {"date_heure", "type_operation"}:
                        continue
                    try:
                        valeurs[k] = int(valeurs[k])
                    except (TypeError, ValueError):
                        raise ValueError(f"{k} doit être un entier") from None
                operation = Operation.model_validate(valeurs)
                fraude = int(ligne["fraude"]) if ligne.get("fraude") else None
                if fraude not in (None, 0, 1):
                    raise ValueError("fraude doit valoir 0 ou 1")
            except ValidationError as exc:
                rejets.append((numero, ", ".join(str(e["loc"][0]) for e in exc.errors())))
            except (TypeError, ValueError) as exc:
                rejets.append((numero, str(exc)))
            else:
                vus.add(identifiant)
                valides.append((identifiant, *operation.model_dump().values(), fraude))
    return valides, rejets


def importer(lignes):
    with connexion() as db:
        with db.cursor() as cur:
            cur.executemany("""
                insert into jappo.transactions (
                    id_transaction, date_heure, type_operation, montant_fcfa, solde_avant_fcfa,
                    anciennete_compte_jours, nb_operations_24h, nouveau_beneficiaire, nouvel_appareil, fraude
                ) values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                on conflict (id_transaction) do nothing
            """, lignes)
            return cur.rowcount


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?")
    parser.add_argument("--initialiser", action="store_true")
    parser.add_argument("--ecrire", action="store_true")
    args = parser.parse_args()
    if not args.csv and not args.initialiser:
        parser.error("Indiquez un fichier CSV ou --initialiser.")
    if args.initialiser:
        with connexion() as db:
            db.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        print("Schéma jappo prêt.")
    if args.csv:
        valides, rejets = lire_csv(args.csv)
        for ligne, raison in rejets:
            print(f"Ligne {ligne} refusée ({raison}).")
        print(f"{len(valides)} conformes, {len(rejets)} refusées.")
        if args.ecrire:
            print(f"{importer(valides)} lignes ajoutées à PostgreSQL.")


if __name__ == "__main__":
    main()
