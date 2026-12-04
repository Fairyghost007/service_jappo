"""Tableau de bord Streamlit. Lancez-le dans votre environnement de cours."""
import pandas as pd
import streamlit as st

from stockage import lire_alertes, lire_evenements
from surveillance import FENETRE, ORIGINES, evaluer, mesurer

st.set_page_config(page_title="Jàppo Pay · Surveillance", layout="wide")
st.title("Surveillez les décisions du service de Jàppo Pay")
origine = st.selectbox("Choisissez la série à afficher", ORIGINES)


@st.fragment(run_every="15s")
def afficher():
    try:
        lignes = lire_evenements(origine)[-FENETRE:]
        reference = mesurer(lire_evenements("reference")[-FENETRE:])
        alertes = lire_alertes(origine)
    except Exception:
        st.error("La base est indisponible. Vérifiez la connexion et le schéma.")
        return
    st.caption(f"Le tableau lit les {FENETRE} derniers événements de la série, toutes les 15 secondes.")
    if not lignes:
        st.info("Envoyez une opération à votre service ou chargez une simulation.")
        return

    m = mesurer(lignes)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Appels", m["appels"])
    c2.metric("Erreurs serveur", f'{m["erreurs_pct"]:.1f} %')
    c3.metric("Latence p95", f'{m["p95_ms"]:.0f} ms')
    c4.metric("Décisions de blocage", m["blocages"])
    st.caption(f'Le contrat a refusé {m["refus"]} opérations. Les blocages sont des décisions du modèle.')
    df = pd.DataFrame(lignes)
    st.subheader("Lisez la latence de chaque événement")
    st.line_chart(df, x="cree_le", y="duree_ms", x_label="Horodatage UTC", y_label="Durée (ms)")
    st.subheader("Comparez le montant médian à la série de référence")
    comparaison = pd.DataFrame({"Série": ["Référence", origine],
                                "Montant médian (FCFA)": [reference["mediane_fcfa"], m["mediane_fcfa"]]})
    st.dataframe(comparaison, hide_index=True)
    st.subheader("Vérifiez les alertes")
    depasses = [k for k, (active, _) in evaluer(m, reference).items() if active]
    if depasses:
        st.warning("Seuil dépassé pour " + ", ".join(depasses) + ".")
    if alertes:
        st.dataframe(alertes, hide_index=True)
    else:
        st.info("Lancez surveillance.py pour enregistrer les changements d’état des alertes.")


afficher()
