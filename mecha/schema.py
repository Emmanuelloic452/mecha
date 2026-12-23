"""
Fiche de controle du silver : ce qu'une donnee nettoyee doit respecter.

Le nettoyage corrige, le schema verifie. Si une seule regle n'est pas tenue,
le pipeline s'arrete au lieu d'entrainer un modele sur une mesure impossible.
Les limites sont physiques, avec une marge autour des valeurs du jeu AI4I.
"""
from __future__ import annotations

import pandera.pandas as pa

BINAIRE = pa.Check.isin([0, 1])

SCHEMA_SILVER = pa.DataFrameSchema(
    {
        "UDI": pa.Column(int, unique=True),
        "Type": pa.Column(str, pa.Check.isin(["L", "M", "H"])),
        "usine": pa.Column(str, pa.Check.isin(["FR-01", "ES-01"])),
        "Air temperature [K]": pa.Column(float, pa.Check.in_range(290, 310)),
        "Process temperature [K]": pa.Column(float, pa.Check.in_range(300, 320)),
        "Rotational speed [rpm]": pa.Column(int, pa.Check.in_range(1000, 3000)),
        # Une broche qui usine force toujours : un couple nul est une panne de capteur.
        "Torque [Nm]": pa.Column(float, pa.Check.in_range(0, 100, include_min=False)),
        "Tool wear [min]": pa.Column(int, pa.Check.in_range(0, 300)),
        "Machine failure": pa.Column(int, BINAIRE),
    },
    checks=pa.Check(
        lambda df: df["Process temperature [K]"] > df["Air temperature [K]"],
        error="la piece doit etre plus chaude que l'air de l'atelier",
    ),
)
