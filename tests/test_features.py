"""Tests unitaires sur la construction des features (plan de test, U-05 a U-07)."""
import numpy as np
import pandas as pd

from mecha.features import (
    aligner,
    classer_usure,
    construire_features,
    encoder,
    matrice_modele,
    nettoyer_nom,
    preparer,
)


def test_u06_puissance_mecanique(echantillon):
    """40 Nm a 1500 rpm doit donner entre 6000 et 6600 W."""
    df = construire_features(echantillon)
    puissance = df.loc[0, "puissance_w"]
    assert 6000 < puissance < 6600, f"puissance hors plage : {puissance}"


def test_gradient_thermique(echantillon):
    df = construire_features(echantillon)
    assert np.allclose(df["delta_temp"], df["Process temperature [K]"] - df["Air temperature [K]"])


def test_paliers_usure():
    assert classer_usure(0) == "neuf"
    assert classer_usure(49.9) == "neuf"
    assert classer_usure(50) == "use"
    assert classer_usure(149.9) == "use"
    assert classer_usure(150) == "critique"


def test_noms_colonnes_sans_crochets(echantillon):
    """XGBoost refuse [ ] < > : aucun nom de feature ne doit en contenir."""
    X = preparer(echantillon)
    interdits = set("[]<>")
    for colonne in X.columns:
        assert not (interdits & set(colonne)), colonne


def test_nettoyer_nom():
    assert nettoyer_nom("Air temperature [K]") == "Air_temperature_K"
    assert nettoyer_nom("Torque [Nm]") == "Torque_Nm"


def test_matrice_sans_fuite_de_cible(echantillon):
    """La cible et les modes de defaillance ne doivent jamais entrer."""
    X = preparer(echantillon)
    for interdit in ["Machine_failure", "TWF", "HDF", "PWF", "OSF", "RNF"]:
        assert interdit not in X.columns


def test_alignement_ajoute_les_colonnes_absentes(echantillon):
    """Une requete ne porte qu'une usine : les autres colonnes valent 0."""
    une_ligne = echantillon.head(1)
    X = matrice_modele(encoder(construire_features(une_ligne)))
    attendues = list(X.columns) + ["usine_ES-01", "wear_critique"]
    aligne = aligner(X, attendues)
    assert list(aligne.columns) == attendues
    assert aligne["usine_ES-01"].iloc[0] == 0


def test_alignement_est_deterministe(echantillon):
    """Deux appels identiques produisent exactement la meme matrice."""
    a, b = preparer(echantillon), preparer(echantillon)
    pd.testing.assert_frame_equal(a, b)
