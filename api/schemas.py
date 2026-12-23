"""
Contrat d'interface de l'API.

Les bornes ne sont pas decoratives : une temperature a 500 K ou un couple
negatif ne sort pas d'une CNC, il sort d'un capteur en panne ou d'un mauvais
mapping cote appelant. Mieux vaut un 422 explicite qu'une prediction
silencieuse sur une valeur aberrante.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Piece(BaseModel):
    type_produit: Literal["L", "M", "H"] = Field(
        ..., description="Gamme de precision de la piece")
    usine: Literal["FR-01", "ES-01"] = Field(
        ..., description="Site de production")
    air_temperature_k: float = Field(
        ..., ge=250, le=350, description="Temperature air ambiant, en kelvin")
    process_temperature_k: float = Field(
        ..., ge=250, le=400, description="Temperature process, en kelvin")
    rotational_speed_rpm: float = Field(
        ..., gt=0, le=5000, description="Vitesse de rotation, en tours/minute")
    torque_nm: float = Field(
        ..., ge=0, le=200, description="Couple, en newton-metre")
    tool_wear_min: float = Field(
        ..., ge=0, le=500, description="Usure outil cumulee, en minutes")

    model_config = {
        "json_schema_extra": {
            "examples": [{
                "type_produit": "M",
                "usine": "FR-01",
                "air_temperature_k": 300.2,
                "process_temperature_k": 310.5,
                "rotational_speed_rpm": 1420,
                "torque_nm": 48.6,
                "tool_wear_min": 212,
            }]
        }
    }


class Lot(BaseModel):
    pieces: list[Piece] = Field(..., min_length=1, max_length=5000)


class AlerteSortie(BaseModel):
    code: str
    priorite: str
    moteur: str
    message: str
    valeur: float
    seuil: float


class Prediction(BaseModel):
    probabilite_panne: float = Field(..., ge=0, le=1)
    priorite: str | None = Field(
        None, description="Priorite la plus haute levee, ou null si aucune alerte")
    alertes: list[AlerteSortie]
    usine: str


class ReponseLot(BaseModel):
    predictions: list[Prediction]
    nombre: int
    alertes_p1: int


class Sante(BaseModel):
    status: str
    modele_charge: bool
    modele: str | None = None
    version_api: str


class Configuration(BaseModel):
    modele: str
    metriques: dict
    nombre_features: int
    seuils_modele: dict
    seuils_metier: dict
    rafraichissement_minutes: int
