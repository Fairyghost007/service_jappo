from pathlib import Path
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from app import creer_app
from contrat import Operation
from demo import charger_demo
from importer import lire_csv
from simulation import lot
from surveillance import evaluer, mesurer

EXEMPLE = {
    "date_heure": "2026-12-04 09:05:00", "type_operation": "envoi", "montant_fcfa": 15000,
    "solde_avant_fcfa": 80000, "anciennete_compte_jours": 600, "nb_operations_24h": 2,
    "nouveau_beneficiaire": 0, "nouvel_appareil": 0,
}


@pytest.fixture
def service():
    journal = Mock()
    with TestClient(creer_app(charger_demo, journal)) as client:
        yield client, journal


def test_statut_et_version(service):
    client, _ = service
    assert client.get("/").json()["version_modele"] == "demo-locale"
    assert client.get("/").json()["version_service"] == "3"


def test_operation_conforme(service):
    client, journal = service
    reponse = client.post("/predire", json=EXEMPLE)
    assert reponse.status_code == 200
    assert reponse.json() == {"probabilite_fraude": 0.2, "decision": "accepter", "version": "demo-locale"}
    evenement, = journal.call_args.args
    assert evenement[:2] == ("api", 200)
    assert evenement[2] >= 0
    assert evenement[3:] == (15000, 0.2, "accepter", "demo-locale")


@pytest.mark.parametrize(("champ", "valeur"), [
    ("montant_fcfa", -1), ("montant_fcfa", "15000"), ("montant_fcfa", 5_000_001),
    ("solde_avant_fcfa", -1), ("date_heure", "2026-02-30 09:05:00"),
    ("type_operation", "international"), ("nouvel_appareil", 2),
    ("nouvel_appareil", True), ("nb_operations_24h", None), ("colonne_inconnue", 42),
])
def test_entree_refusee(service, champ, valeur):
    client, journal = service
    reponse = client.post("/predire", json={**EXEMPLE, champ: valeur})
    assert reponse.status_code == 422
    assert champ in reponse.json()["champs"][0]
    assert journal.call_args.args[0][3:6] == (None, None, None)


def test_champ_absent(service):
    client, _ = service
    operation = {k: v for k, v in EXEMPLE.items() if k != "montant_fcfa"}
    assert client.post("/predire", json=operation).status_code == 422


def test_panne_de_stockage(service):
    client, journal = service
    journal.side_effect = OSError("détail interne")
    reponse = client.post("/predire", json=EXEMPLE)
    assert reponse.status_code == 503
    assert reponse.json() == {"erreur": "journal_indisponible"}


def test_lot_csv():
    lot_path = Path(__file__).resolve().parents[1] / "donnees" / "jappo_lot_2026-12-04.csv"
    valides, rejets = lire_csv(lot_path)
    assert (len(valides), len(rejets)) == (4, 6)
    assert len({ligne[0] for ligne in valides}) == len(valides)
    assert set(Operation.model_fields) == set(EXEMPLE)


def statistiques(serie, reprise=False):
    colonnes = ["origine", "code_http", "duree_ms", "montant_fcfa", "probabilite", "decision", "version_modele"]
    return mesurer([dict(zip(colonnes, evenement)) for evenement in lot(serie, reprise)])


def test_alertes_et_retour():
    reference = statistiques("reference")
    assert reference["mediane_fcfa"] == 20000
    assert not any(active for active, _ in evaluer(reference, reference).values())
    incident = evaluer(statistiques("incident"), reference)
    assert incident["erreurs_5xx"] == (True, 30)
    assert incident["p95_ms"] == (True, 457)
    assert incident["derive_montant_pct"][0] is False
    derive = evaluer(statistiques("derive"), reference)
    assert derive["derive_montant_pct"] == (True, 100)
    assert not any(active for active, _ in evaluer(statistiques("incident", True), reference).values())
