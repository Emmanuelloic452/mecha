"""Imputation des mesures manquantes, partagee par le notebook 03 et les tests."""
from __future__ import annotations

import pandas as pd


def imputer(df: pd.DataFrame, colonnes: list[str]) -> pd.DataFrame:
    """
    Remplace chaque trou par la mediane des pieces de meme usine et meme gamme.

    Une gamme rare peut n'avoir aucune mesure sur un site : la mediane du
    groupe n'existe pas, et on se replie sur celle de tout le jeu fourni.
    """
    df = df.copy()
    for colonne in colonnes:
        du_groupe = df.groupby(["usine", "Type"])[colonne].transform("median")
        df[colonne] = df[colonne].fillna(du_groupe).fillna(df[colonne].median())
    return df
