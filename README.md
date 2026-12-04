# Faites évoluer le service de Jàppo Pay en version 3

Travaillez avec les données fictives de MIA 506. Reprenez le dépôt GitHub de la journée 2 et créez une branche `j3`. Copiez le contenu de `service-v3` à la racine de cette branche, dossiers cachés compris. Gardez votre `modele.py`, le registre et les fichiers `.joblib` de la journée 2. Le service Render de la journée 2 continue de suivre sa branche d’origine.

## Vérifiez les données et les réponses

Dans le terminal du dépôt, vérifiez Python avec `python --version`. Pour ouvrir un environnement Python 3.12 sur macOS ou Linux, lancez `python3.12 -m venv .venv` puis `source .venv/bin/activate`. Sous Windows avec PowerShell, lancez `py -3.12 -m venv .venv` puis `.\.venv\Scripts\Activate.ps1`. Vous pouvez aussi utiliser le terminal de votre environnement GitHub. Exécutez ensuite ces commandes.

```sh
python -m pip install -r requirements-test.txt
python importer.py donnees/jappo_lot_2026-12-04.csv
python -m pytest -q
```

Pour essayer le service sur votre machine avec votre modèle, lancez `python -m uvicorn app:app`. Si l’artefact de la journée 2 manque, lancez `python -m uvicorn demo:app`. Cette variante utilise une règle fictive locale. Ouvrez http://127.0.0.1:8000/docs et collez le contenu de `donnees/operation.json` dans `POST /predire`.

## Déployez la branche qui passe les tests

Poussez la branche `j3`. GitHub Actions exécute `python -m pytest -q` sur chaque envoi. Créez un nouveau service d’atelier Docker sur Render, lié à `j3`. Dans les paramètres du service, sélectionnez **Auto-Deploy → After CI Checks Pass**. Vérifiez le SHA du commit sur GitHub et dans Render. Vérifiez aussi `GET /` sur le nouveau service. Le champ `revision` affiche la révision de Render, et `version_modele` affiche l’artefact chargé.

## Importez les transactions dans Supabase

Dans un projet Supabase réservé à l’atelier, ouvrez **Connect** et choisissez **Session pooler**. Copiez la chaîne PostgreSQL et remplissez le mot de passe de la base. Ajoutez `sslmode=require` aux paramètres de connexion. Définissez `DATABASE_URL` dans vos variables d’environnement locales et, plus tard, dans les variables d’environnement du service Render v3. Les secrets restent dans ces environnements. Le schéma `jappo` sert au stockage privé de l’exercice.

```sh
python importer.py --initialiser
python importer.py donnees/jappo_lot_2026-12-04.csv --ecrire
python importer.py jappo_transactions.csv --ecrire
```

Pour la dernière commande, téléchargez d’abord le [CSV de référence du cours](https://janerikmeidell.com/UMEF/ia-production/files/jappo_transactions.csv) dans le dossier de travail ou donnez son chemin. Dans le SQL Editor, utilisez ces requêtes de lecture.

```sql
select count(*) from jappo.transactions;
select code_http, count(*) from jappo.evenements
where origine = 'api' group by code_http order by code_http;
```

Après avoir défini la variable dans Render, vérifiez que `GET /` annonce `stockage_actif: true`. Envoyez une opération conforme et une opération refusée. Le journal conserve le statut, la durée, la version et, si le modèle répond, son score et sa décision. Une réponse 503 signale que le journal configuré est indisponible.

## Surveillez le service et simulez la reprise

```sh
python -m pip install -r requirements-monitoring.txt
python simulation.py reference
python -m streamlit run dashboard.py
```

Depuis un autre terminal avec le même environnement, lancez `python surveillance.py incident --toutes-les 15`. Dans Streamlit, choisissez `incident`. Depuis un troisième terminal, lancez les commandes ci-dessous une par une et attendez de voir l’alerte avant d’envoyer la reprise.

```sh
python simulation.py incident
python simulation.py incident --reprise
```

Après la reprise, arrêtez la boucle avec Ctrl+C. Lancez `python surveillance.py derive --toutes-les 15` dans le terminal de surveillance. Passez à `derive` dans Streamlit et exécutez `python simulation.py derive` dans le terminal de simulation. Le programme de surveillance contrôle la fenêtre active toutes les 15 secondes et enregistre chaque changement d’état en base. Utilisez Ctrl+C pour l’arrêter. Le tableau permet aussi de consulter la série `api`.

## Consultez les procédures officielles

- [Exécutez les tests Python dans GitHub Actions](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)
- [Déclenchez un déploiement Render après les contrôles](https://render.com/docs/deploys#configuring-auto-deploys)
- [Connectez votre code à PostgreSQL sur Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres)
- [Actualisez un panneau dans Streamlit](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment)
