"""
Tests sur la qualite des donnees (plan de test, U-01 a U-04).

Ils portent sur le vrai code du pipeline et sur sa vraie sortie. U-03, la
coherence des temperatures, est verifiee par le schema (tests/test_schema.py).
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from mecha.features import CAPTEURS
from mecha.nettoyage import imputer
from mecha.schema import SCHEMA_SILVER

COUPLE = "Torque [Nm]"


@pytest.fixture
def pieces() -> pd.DataFrame:
    """Trois pieces M et une L a Lyon, dont une M sans mesure de couple."""
    return pd.DataFrame({
        "usine": ["FR-01"] * 4,
        "Type": ["M", "M", "M", "L"],
        COUPLE: [40.0, 50.0, np.nan, 90.0],
    })


def test_u02_mediane_de_la_meme_usine_et_gamme(pieces):
    """45 est la mediane des M. Celle de toutes les pieces serait 50."""
    assert imputer(pieces, [COUPLE]).loc[2, COUPLE] == 45.0


def test_u02bis_repli_quand_le_groupe_est_vide(pieces):
    """Une seule piece H, sans mesure : on prend la mediane de tout le jeu."""
    pieces.loc[2, "Type"] = "H"
    assert imputer(pieces, [COUPLE]).loc[2, COUPLE] == 50.0


def test_mesures_presentes_inchangees(pieces):
    assert imputer(pieces, [COUPLE])[COUPLE].drop(2).tolist() == [40.0, 50.0, 90.0]


SILVER = Path(__file__).resolve().parents[1] / "data" / "silver"


@pytest.mark.skipif(not list(SILVER.glob("*.parquet")),
                    reason="silver absent : lancer python scripts/pipeline.py")
def test_u01_u04_silver_sans_doublon_ni_trou():
    """Une piece en double peut tomber a la fois dans l'entrainement et le test."""
    silver = pd.concat([pd.read_parquet(f) for f in SILVER.glob("*.parquet")])
    assert len(silver) == 10_000
    assert silver["UDI"].is_unique
    assert silver[CAPTEURS].notna().all().all()
    SCHEMA_SILVER.validate(silver)
