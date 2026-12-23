"""
Recree le jeu source du projet : le fichier officiel AI4I 2020, sali.

Le fichier officiel (data/raw/ai4i2020_uci.csv, Stephan Matzka, UCI ML
Repository, CC BY 4.0) est trop propre pour ressembler a une remontee SCADA.
On y injecte donc huit defauts realistes. La graine est fixe : le fichier
obtenu est celui de la soutenance, a l'octet pres (tests/test_donnees.py).

L'ordre des tirages compte. En deplacer un seul donnerait un autre fichier,
donc d'autres scores.

Usage :
    python scripts/generer_donnees.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
OFFICIEL = RACINE / "data" / "raw" / "ai4i2020_uci.csv"
BRUT = RACINE / "data" / "raw" / "ai4i2020.csv"

GRAINE = 42
AIR = "Air temperature [K]"
PROCESS = "Process temperature [K]"
VITESSE = "Rotational speed [rpm]"
COUPLE = "Torque [Nm]"
USURE = "Tool wear [min]"
CAPTEURS = [AIR, PROCESS, VITESSE, COUPLE, USURE]

TEXTES = ["N/A", "null", "-", "NaN", "#ERROR", ""]
ENCODAGES = {
    "L": ["l", " L", "L ", " l "],
    "M": ["m", " M", "M ", " m "],
    "H": ["h", " H", "H "],
}


def salir(propre: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les huit defauts, dans l'ordre."""
    rng = np.random.default_rng(GRAINE)
    # En "object", chaque case garde son type : entier, decimal, texte ou vide.
    df = propre.astype(dict.fromkeys(CAPTEURS, object))

    # 1. Capteur muet : 250 mesures manquantes par capteur.
    for capteur in CAPTEURS:
        df.loc[rng.choice(len(df), 250, replace=False), capteur] = np.nan

    # 2. Retransmission reseau : 70 pieces remontees deux fois.
    doublons = df.iloc[rng.choice(len(df), 70, replace=False)]
    df = pd.concat([df, doublons], ignore_index=True)

    def tirer(nombre: int) -> np.ndarray:
        return rng.choice(len(df), nombre, replace=False)

    # 3. Pic electrique : couple multiplie par 8 a 12, vitesse saturee.
    lignes = tirer(20)
    df.loc[lignes, COUPLE] *= rng.uniform(8, 12, 20)
    df.loc[tirer(20), VITESSE] = 99999

    # 4. Mauvais parsing SCADA : du texte dans une colonne numerique.
    for capteur in [COUPLE, USURE]:
        lignes = tirer(30)
        df.loc[lignes, capteur] = rng.choice(TEXTES, 30)

    # 5. Codes d'erreur renvoyes par les capteurs.
    df.loc[tirer(20), AIR] = -1.0
    df.loc[tirer(20), PROCESS] = 999.9

    # 6. Saisie manuelle de la gamme : casse et espaces.
    for ligne in tirer(50):
        df.loc[ligne, "Type"] = rng.choice(ENCODAGES[df.loc[ligne, "Type"]])

    # 7. Capteur de couple hors service : il renvoie zero.
    df.loc[tirer(30), COUPLE] = 0.0

    # 8. Erreur de saisie : panne declaree sans mode de defaillance.
    df.loc[tirer(15), "Machine failure"] = 1

    return df.sample(frac=1, random_state=GRAINE)


def main(sortie: Path = BRUT) -> None:
    df = salir(pd.read_csv(OFFICIEL, encoding="utf-8-sig"))
    # Fin de ligne imposee : Windows ecrirait sinon un fichier different.
    df.to_csv(sortie, index=False, lineterminator="\n")
    print(f"{OFFICIEL.name} + 8 defauts -> {sortie.name} ({len(df)} lignes)")


if __name__ == "__main__":
    main()
