"""
Chargement du modele et preparation d'une requete de scoring.

Le modele et la liste de ses features sont lus une fois au demarrage. La
liste vient du fichier produit a l'entrainement, jamais d'une constante
recopiee a la main : c'est la seule facon de garantir que l'ordre des
colonnes servi est celui qui a ete appris.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from mecha.features import aligner, construire_features, encoder, matrice_modele

RACINE = Path(__file__).resolve().parents[1]
CHEMIN_MODELE = RACINE / "data" / "gold" / "best_model.joblib"
CHEMIN_INFO = RACINE / "data" / "gold" / "best_model_info.json"


class ModeleIndisponible(RuntimeError):
    """Le modele n'a pas ete entraine : lancer scripts/pipeline.py."""


@lru_cache(maxsize=1)
def charger() -> tuple[Any, dict[str, Any]]:
    if not CHEMIN_MODELE.exists() or not CHEMIN_INFO.exists():
        raise ModeleIndisponible(
            "Modele absent. Lancer : python scripts/pipeline.py"
        )
    return joblib.load(CHEMIN_MODELE), json.loads(CHEMIN_INFO.read_text())


def modele_disponible() -> bool:
    return CHEMIN_MODELE.exists() and CHEMIN_INFO.exists()


def _vers_dataframe(pieces: list[dict[str, Any]]) -> pd.DataFrame:
    """Repasse du vocabulaire de l'API a celui du jeu d'entrainement."""
    return pd.DataFrame([{
        "Type": p["type_produit"],
        "usine": p["usine"],
        "Air temperature [K]": p["air_temperature_k"],
        "Process temperature [K]": p["process_temperature_k"],
        "Rotational speed [rpm]": p["rotational_speed_rpm"],
        "Torque [Nm]": p["torque_nm"],
        "Tool wear [min]": p["tool_wear_min"],
    } for p in pieces])


def scorer(pieces: list[dict[str, Any]]) -> list[float]:
    """Probabilite de panne pour chaque piece, dans l'ordre recu."""
    modele, info = charger()
    X = matrice_modele(encoder(construire_features(_vers_dataframe(pieces))))
    X = aligner(X, info["features"])
    return [float(p) for p in modele.predict_proba(X)[:, 1]]


def mesures_pour_alertes(piece: dict[str, Any]) -> dict[str, float]:
    """Sous-ensemble des mesures que les moteurs de seuils savent lire."""
    return {
        "tool_wear_min": piece["tool_wear_min"],
        "process_temperature_k": piece["process_temperature_k"],
        "torque_nm": piece["torque_nm"],
    }


def zscores(piece: dict[str, Any]) -> dict[str, float]:
    """Ecart du couple a son historique, en nombre d'ecarts-types."""
    historique = charger()[1]["couple_historique"]
    ecart = piece["torque_nm"] - historique["moyenne"]
    return {"Couple": ecart / historique["ecart_type"]}
