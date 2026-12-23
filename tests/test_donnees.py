"""Le jeu source doit rester celui de la soutenance."""
import hashlib

import pandas as pd

from mecha.features import CAPTEURS
from scripts.generer_donnees import main

# Empreinte du fichier d'origine, enregistree par DVC pendant le projet.
MD5_ORIGINE = "3e6b160c59373af47c5dbf9f5b7c9cdd"


def test_fichier_identique_a_l_original(tmp_path):
    main(tmp_path / "jeu.csv")
    contenu = (tmp_path / "jeu.csv").read_bytes()
    assert hashlib.md5(contenu).hexdigest() == MD5_ORIGINE


def test_chaque_defaut_est_present(tmp_path):
    """Si l'empreinte change, ces comptes disent quel defaut a bouge."""
    main(tmp_path / "jeu.csv")
    df = pd.read_csv(tmp_path / "jeu.csv")

    assert len(df) == 10_070
    assert df["UDI"].duplicated().sum() == 70
    assert df["Machine failure"].sum() == 356
    assert df["Type"].nunique() == 13
    assert df[CAPTEURS].isna().sum().tolist() == [251, 248, 251, 273, 271]
