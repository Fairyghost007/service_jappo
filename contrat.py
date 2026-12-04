"""Le même contrat vérifie une ligne CSV convertie et un objet reçu par l’API."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Operation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    date_heure: str
    type_operation: Literal["envoi", "paiement_marchand", "retrait", "depot"]
    montant_fcfa: int = Field(gt=0, le=5_000_000)
    solde_avant_fcfa: int = Field(ge=0, le=50_000_000)
    anciennete_compte_jours: int = Field(ge=0, le=50_000)
    nb_operations_24h: int = Field(ge=0, le=1_000)
    nouveau_beneficiaire: Literal[0, 1]
    nouvel_appareil: Literal[0, 1]

    @field_validator("date_heure")
    @classmethod
    def date_valide(cls, value):
        # Le modèle de la J2 utilise ce format ; le cas de cours est en UTC.
        if len(value) != 19:
            raise ValueError("Utilisez AAAA-MM-JJ HH:MM:SS.")
        date = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        if date.strftime("%Y-%m-%d %H:%M:%S") != value:
            raise ValueError("Utilisez AAAA-MM-JJ HH:MM:SS.")
        return value

    @field_validator("nouveau_beneficiaire", "nouvel_appareil", mode="before")
    @classmethod
    def drapeau_entier(cls, value):
        if type(value) is not int:
            raise ValueError("Utilisez l’entier 0 ou 1.")
        return value
