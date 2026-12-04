"""Réponse fictive pour tester le service local avant de reprendre le modèle de J2."""
from app import creer_app


def charger_demo():
    def predire(operation):
        risque = 0.8 if operation["nouvel_appareil"] else 0.2
        return {"probabilite_fraude": risque, "decision": "bloquer" if risque >= 0.6 else "accepter"}

    return predire, "demo-locale"


app = creer_app(charger_demo)
