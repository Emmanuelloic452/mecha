"""
Fournit le jeu de donnees source du projet.

Le PoC s'appuie sur AI4I 2020 Predictive Maintenance Dataset (Stephan Matzka,
UCI ML Repository, CC BY 4.0). Si data/raw/ai4i2020.csv est present, il est
utilise tel quel. Sinon, ce script regenere un jeu equivalent en rejouant le
procede generatif publie avec le dataset, de sorte que le depot tourne meme
sans acces reseau.

Un jeu regenere n'est pas le jeu d'origine : les valeurs chiffrees du rapport
de soutenance ne se retrouvent qu'avec le CSV original. Le script le dit
explicitement a l'execution.

Usage :
    python scripts/generer_donnees.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
BRUT = RACINE / "data" / "raw" / "ai4i2020.csv"

N = 10_000
GRAINE = 42
PUISSANCE_NOMINALE_W = 6067
USURE_PAR_TYPE = {"L": 2, "M": 3, "H": 5}
SEUIL_OSF = {"L": 11_000, "M": 12_000, "H": 13_000}


def generer(n: int = N, graine: int = GRAINE) -> pd.DataFrame:
    rng = np.random.default_rng(graine)

    types = rng.choice(["L", "M", "H"], size=n, p=[0.5, 0.3, 0.2])

    # Temperature air : marche aleatoire normalisee a 2 K d'ecart-type.
    marche = np.cumsum(rng.normal(0, 1, n))
    air = 300.0 + 2.0 * (marche - marche.mean()) / marche.std()
    # Temperature process : 10 K au-dessus, bruit de 1 K.
    process = air + 10.0 + rng.normal(0, 1, n)

    vitesse = np.clip(rng.normal(1538, 150, n), 1168, 2886)
    # Couple deduit d'une puissance mecanique quasi constante : couple et
    # vitesse sont inversement lies, comme sur le parc reel.
    couple = np.clip(PUISSANCE_NOMINALE_W * 60 / (2 * np.pi) / vitesse
                     + rng.normal(0, 7, n), 3.8, None)

    # Usure outil : cumul par piece selon la gamme. L'outil est change quand
    # il atteint sa limite ; c'est a cet instant precis, et seulement la,
    # qu'une defaillance d'usure peut survenir.
    usure = np.empty(n)
    remplacement = np.zeros(n, dtype=bool)
    courante = 0.0
    limite = rng.integers(200, 241)
    for i, t in enumerate(types):
        courante += USURE_PAR_TYPE[t]
        usure[i] = courante
        if courante >= limite:
            remplacement[i] = True
            courante = 0.0
            limite = rng.integers(200, 241)

    df = pd.DataFrame({
        "UDI": np.arange(1, n + 1),
        "Product ID": [f"{t}{47_180 + i}" for i, t in enumerate(types)],
        "Type": types,
        "Air temperature [K]": air.round(1),
        "Process temperature [K]": process.round(1),
        "Rotational speed [rpm]": vitesse.round().astype(int),
        "Torque [Nm]": couple.round(1),
        "Tool wear [min]": usure.astype(int),
    })

    # Les cinq modes de defaillance, selon les regles publiees du dataset.

    # TWF : l'outil arrive en fin de vie. Il est le plus souvent change a
    # temps ; sinon il lache.
    df["TWF"] = (remplacement & (rng.random(n) < 0.35)).astype(int)

    df["HDF"] = (
        ((df["Process temperature [K]"] - df["Air temperature [K]"]) < 8.6)
        & (df["Rotational speed [rpm]"] < 1380)
    ).astype(int)

    puissance = df["Torque [Nm]"] * df["Rotational speed [rpm]"] * 2 * np.pi / 60
    df["PWF"] = ((puissance < 3500) | (puissance > 9000)).astype(int)

    limite_osf = df["Type"].map(SEUIL_OSF)
    df["OSF"] = ((df["Tool wear [min]"] * df["Torque [Nm]"]) > limite_osf).astype(int)

    df["RNF"] = (rng.random(n) < 0.002).astype(int)

    df["Machine failure"] = df[["TWF", "HDF", "PWF", "OSF", "RNF"]].max(axis=1)

    return df[[
        "UDI", "Product ID", "Type",
        "Air temperature [K]", "Process temperature [K]",
        "Rotational speed [rpm]", "Torque [Nm]", "Tool wear [min]",
        "Machine failure", "TWF", "HDF", "PWF", "OSF", "RNF",
    ]]


def obtenir() -> tuple[pd.DataFrame, str]:
    """Retourne le jeu source et son origine."""
    if BRUT.exists():
        return pd.read_csv(BRUT), "original"
    return generer(), "regenere"


def main() -> None:
    BRUT.parent.mkdir(parents=True, exist_ok=True)
    if BRUT.exists():
        df = pd.read_csv(BRUT)
        print(f"Jeu original deja present : {BRUT} ({len(df)} lignes)")
        return
    df = generer()
    df.to_csv(BRUT, index=False)
    print(f"Jeu regenere ecrit dans {BRUT}")
    print(f"  {len(df)} lignes, taux de panne {df['Machine failure'].mean():.2%}")
    print("  Attention : jeu regenere, pas le fichier AI4I d'origine.")
    print("  Les chiffres du rapport de soutenance supposent le CSV original.")


if __name__ == "__main__":
    main()
