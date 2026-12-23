"""Le controle du silver laisse passer le bon et refuse l'impossible."""
import pandas as pd
import pytest
from pandera.errors import SchemaError

from mecha.schema import SCHEMA_SILVER


def test_silver_correct_accepte(echantillon):
    SCHEMA_SILVER.validate(echantillon)


@pytest.mark.parametrize("colonne, valeur", [
    ("Torque [Nm]", 0.0),                    # capteur de couple muet
    ("Torque [Nm]", -2.6),                   # couple negatif
    ("Process temperature [K]", 999.9),      # code d'erreur capteur
    ("Process temperature [K]", 300.0),      # piece pas plus chaude que l'air
    ("Torque [Nm]", None),                   # mesure manquante
    ("Type", " l "),                         # gamme mal saisie
])
def test_valeur_impossible_refusee(echantillon, colonne, valeur):
    echantillon.loc[0, colonne] = valeur
    with pytest.raises(SchemaError):
        SCHEMA_SILVER.validate(echantillon)


def test_piece_en_double_refusee(echantillon):
    double = pd.concat([echantillon, echantillon.head(1)], ignore_index=True)
    with pytest.raises(SchemaError):
        SCHEMA_SILVER.validate(double)
