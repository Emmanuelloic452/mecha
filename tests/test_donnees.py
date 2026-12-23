"""Le jeu source doit rester celui de la soutenance, defaut par defaut."""
import pandas as pd

from mecha.features import CAPTEURS
from scripts.generer_donnees import OFFICIEL, salir


def test_jeu_identique_a_celui_du_notebook_01(tmp_path):
    """Les valeurs attendues sont celles relevees dans le notebook 01."""
    chemin = tmp_path / "jeu.csv"
    salir(pd.read_csv(OFFICIEL, encoding="utf-8-sig")).to_csv(chemin, index=False)
    df = pd.read_csv(chemin)

    assert len(df) == 10_070
    assert df["UDI"].head(3).tolist() == [1122, 319, 9134]
    assert df["UDI"].duplicated().sum() == 70
    assert df.duplicated().sum() == 65
    assert df["Machine failure"].sum() == 356
    assert df[CAPTEURS].isna().sum().tolist() == [251, 248, 251, 273, 271]
