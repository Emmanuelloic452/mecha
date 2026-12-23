"""Tests sur la qualite des donnees (plan de test, U-01 a U-04)."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


def _nettoyer(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rejoue le nettoyage bronze -> silver : doublons puis imputation.

    La mediane est prise par groupe usine x gamme, puis globalement pour les
    groupes ou toutes les valeurs manquent. Sans ce repli, un site qui
    demarre ou une gamme rare ressort avec des trous.
    """
    df = df.drop_duplicates()
    numeriques = df.select_dtypes(include=[np.number]).columns
    impute = {}
    for c in numeriques:
        par_groupe = df.groupby(["usine", "Type"])[c].transform("median")
        impute[c] = df[c].fillna(par_groupe).fillna(df[c].median())
    return df.assign(**impute)


def test_u01_suppression_doublons(echantillon):
    avec_doublon = pd.concat([echantillon, echantillon.head(2)], ignore_index=True)
    assert _nettoyer(avec_doublon).duplicated().sum() == 0


def test_u02_imputation_mediane_par_groupe(echantillon):
    troue = echantillon.copy()
    troue.loc[0, "Torque [Nm]"] = np.nan
    nettoye = _nettoyer(troue)
    assert nettoye["Torque [Nm]"].isna().sum() == 0


def test_u02bis_repli_mediane_globale(echantillon):
    """
    Groupe sans aucune valeur : l'imputation retombe sur la mediane globale.

    FR-01 / M ne compte qu'une ligne dans l'echantillon. En la vidant, la
    mediane de groupe n'existe pas, et seul le repli evite de laisser un trou.
    """
    troue = echantillon.copy()
    troue.loc[0, "Torque [Nm]"] = np.nan
    nettoye = _nettoyer(troue)
    assert nettoye.loc[0, "Torque [Nm]"] == troue["Torque [Nm]"].median()


def test_u04_completude_post_nettoyage(echantillon):
    troue = echantillon.copy()
    troue.loc[1, "Tool wear [min]"] = np.nan
    troue.loc[2, "Air temperature [K]"] = np.nan
    nettoye = _nettoyer(troue)
    completude = 1 - nettoye.isna().sum().sum() / nettoye.size
    assert completude == 1.0


def test_u03_coherence_des_temperatures(echantillon):
    """La temperature process est toujours au-dessus de la temperature air."""
    assert (echantillon["Process temperature [K]"] > echantillon["Air temperature [K]"]).all()


SILVER = Path(__file__).resolve().parents[1] / "data" / "silver"


@pytest.mark.skipif(not list(SILVER.glob("*.parquet")),
                    reason="silver absent : lancer python scripts/pipeline.py")
def test_une_piece_une_ligne_dans_le_silver():
    """
    Une piece en double peut tomber a la fois dans l'entrainement et le test.
    Ici on verifie la vraie sortie du pipeline, pas une copie du nettoyage.
    """
    silver = pd.concat([pd.read_parquet(f) for f in SILVER.glob("*.parquet")])
    assert len(silver) == 10_000
    assert silver["UDI"].is_unique
