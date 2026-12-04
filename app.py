"""Jàppo Pay v3. Le modèle, le registre et les artefacts restent ceux de la J2."""
from contextlib import asynccontextmanager
import logging
import math
import os
import time

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from contrat import Operation
from stockage import journaliser

log = logging.getLogger("uvicorn.error")


def charger_modele():
    import modele
    return modele.predire_v2, str(modele.ART["version"])


def creer_app(charger=charger_modele, enregistrer=None):
    @asynccontextmanager
    async def demarrage(app):
        app.state.predire, app.state.version = charger()
        app.state.enregistrer = enregistrer
        if enregistrer is None and os.environ.get("DATABASE_URL"):
            app.state.enregistrer = journaliser
        yield

    app = FastAPI(title="Jàppo Pay · atelier", lifespan=demarrage)

    @app.middleware("http")
    async def mesurer(request, call_next):
        request.state.debut = time.perf_counter()
        return await call_next(request)

    def noter(request, status, montant=None, resultat=None):
        resultat = resultat or {}
        duree = (time.perf_counter() - request.state.debut) * 1000
        log.info("jappo status=%s duree_ms=%.2f modele=%s", status, duree, app.state.version)
        if app.state.enregistrer is None:
            return True
        try:
            app.state.enregistrer((
                "api", status, duree, montant, resultat.get("probabilite_fraude"),
                resultat.get("decision"), app.state.version,
            ))
        except Exception:
            log.warning("jappo journal_indisponible resultat_avant_journal=%s", status)
            return False
        return True

    @app.exception_handler(RequestValidationError)
    def refuser(request: Request, erreur: RequestValidationError):
        noter(request, 422)
        champs = sorted({".".join(map(str, e["loc"])) for e in erreur.errors()})
        return JSONResponse(status_code=422, content={"erreur": "contrat_invalide", "champs": champs})

    @app.get("/")
    def info():
        return {"service": "jappo-fraude", "version_service": "3", "version_modele": app.state.version,
                "revision": os.getenv("RENDER_GIT_COMMIT", "local")[:12],
                "stockage_actif": app.state.enregistrer is not None}

    @app.post("/predire")
    def predire(operation: Operation, request: Request):
        try:
            resultat = dict(app.state.predire(operation.model_dump()))
            score = float(resultat["probabilite_fraude"])
            decision = resultat["decision"]
            if not math.isfinite(score) or not 0 <= score <= 1 or decision not in {"accepter", "bloquer"}:
                raise ValueError("Réponse inattendue du modèle.")
        except Exception:
            noter(request, 500, operation.montant_fcfa)
            return JSONResponse(status_code=500, content={"erreur": "prediction_indisponible"})

        reponse = {"probabilite_fraude": score, "decision": decision, "version": app.state.version}
        if not noter(request, 200, operation.montant_fcfa, reponse):
            return JSONResponse(status_code=503, content={"erreur": "journal_indisponible"})
        return reponse

    return app


app = creer_app()
