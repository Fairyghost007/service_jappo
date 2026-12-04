"""Le serveur et les outils utilisent une connexion privée à PostgreSQL."""
import os

import psycopg
from psycopg.rows import dict_row


def connexion():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Définissez DATABASE_URL dans votre environnement.")
    return psycopg.connect(url, connect_timeout=5, options="-c statement_timeout=5000")


INSERT_EVENT = """
insert into jappo.evenements
 (origine, code_http, duree_ms, montant_fcfa, probabilite, decision, version_modele)
values (%s, %s, %s, %s, %s, %s, %s)
"""


def journaliser(evenement):
    with connexion() as db:
        db.execute(INSERT_EVENT, evenement)


def lire_evenements(origine):
    # La fenêtre est limitée aux 100 événements les plus récents de la série.
    with connexion() as db, db.cursor(row_factory=dict_row) as cur:
        cur.execute("""
            select cree_le, code_http, duree_ms, montant_fcfa, probabilite, decision, version_modele
            from jappo.evenements
            where origine = %s
            order by cree_le desc, id desc limit 100
        """, (origine,))
        return list(reversed(cur.fetchall()))


def actualiser_alertes(origine, valeurs):
    with connexion() as db:
        for indicateur, (active, valeur) in valeurs.items():
            db.execute("""
                insert into jappo.alertes (origine, indicateur, active, valeur)
                values (%s, %s, %s, %s)
                on conflict (origine, indicateur) do update
                set active = excluded.active, valeur = excluded.valeur, mise_a_jour = now()
                where jappo.alertes.active is distinct from excluded.active
            """, (origine, indicateur, active, valeur))


def lire_alertes(origine):
    with connexion() as db, db.cursor(row_factory=dict_row) as cur:
        cur.execute("""
            select indicateur, active, valeur, mise_a_jour
            from jappo.alertes where origine = %s order by indicateur
        """, (origine,))
        return cur.fetchall()
