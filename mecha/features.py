"""
Construction des features MECHA.

Ce module est la source unique de verite. Les notebooks l'utilisent pour
preparer le jeu d'entrainement, l'API l'utilise pour preparer une requete de
scoring. Sans ca, la moindre divergence entre les deux chaines produit un
ecart entrainement / production invisible jusqu'au jour ou il coute cher.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

CAPTEURS = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]

USINES = ["FR-01", "ES-01"]
TYPES = ["H", "L", "M"]
BINS_USURE = ["critique", "neuf", "use"]

CIBLE = "Machine failure"
COLONNES_HORS_MODELE = [
    "UDI", "Product ID", "timestamp", "pays",
    "TWF", "HDF", "PWF", "OSF", "RNF", CIBLE,
]

# Cycle nominal retenu avec la maintenance pour ramener une puissance
# instantanee a une energie par piece.
CYCLE_NOMINAL_S = 60


def nettoyer_nom(colonne: str) -> str:
    """XGBoost refuse [ ] < > dans les noms de colonnes."""
    return re.sub(r"[\[\]<>]", "", colonne).strip().replace(" ", "_").replace("/", "_")


def classer_usure(minutes: float) -> str:
    """Trois paliers d'usure outil, cales sur le vocabulaire des operateurs."""
    if minutes < 50:
        return "neuf"
    if minutes < 150:
        return "use"
    return "critique"


def construire_features(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les features physiques et les paliers d'usure. N'encode rien."""
    df = df.copy()
    df["delta_temp"] = df["Process temperature [K]"] - df["Air temperature [K]"]
    omega = df["Rotational speed [rpm]"] * 2 * np.pi / 60
    df["puissance_w"] = df["Torque [Nm]"] * omega
    df["ratio_torque_rpm"] = df["Torque [Nm]"] / df["Rotational speed [rpm]"]
    df["energy_per_piece_wh"] = df["puissance_w"] * CYCLE_NOMINAL_S / 3600
    df["tool_wear_bin"] = df["Tool wear [min]"].apply(classer_usure)
    df["torque_x_wear"] = df["Torque [Nm]"] * df["Tool wear [min]"]
    df["temp_x_rpm"] = df["Process temperature [K]"] * df["Rotational speed [rpm]"]
    return df


def encoder(df: pd.DataFrame) -> pd.DataFrame:
    """One-hot sur type produit, usine et palier d'usure."""
    return pd.get_dummies(
        df,
        columns=["Type", "usine", "tool_wear_bin"],
        prefix=["type", "usine", "wear"],
    )


def matrice_modele(df: pd.DataFrame) -> pd.DataFrame:
    """Jeu encode -> matrice numerique, colonnes renommees pour XGBoost."""
    X = df.drop(columns=[c for c in COLONNES_HORS_MODELE if c in df.columns])
    X = X.select_dtypes(include=[np.number, bool])
    X.columns = [nettoyer_nom(c) for c in X.columns]
    return X


def preparer(df: pd.DataFrame) -> pd.DataFrame:
    """Chaine complete, du silver a la matrice prete pour le modele."""
    return matrice_modele(encoder(construire_features(df)))


def aligner(X: pd.DataFrame, colonnes_attendues: list[str]) -> pd.DataFrame:
    """
    Remet la matrice dans l'ordre exact vu a l'entrainement.

    Une requete de scoring ne porte qu'une usine et qu'un type de produit :
    les colonnes one-hot absentes valent 0, et toute colonne inconnue est
    ecartee plutot que de faire echouer la prediction.
    """
    X = X.copy()
    for colonne in colonnes_attendues:
        if colonne not in X.columns:
            X[colonne] = 0
    return X[colonnes_attendues]
