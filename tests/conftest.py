import sys
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))


@pytest.fixture
def echantillon() -> pd.DataFrame:
    """Petit jeu synthetique, suffisant pour rejouer la logique de la chaine."""
    return pd.DataFrame({
        "UDI": [1, 2, 3, 4],
        "Product ID": ["M1", "L2", "H3", "M4"],
        "Type": ["M", "L", "H", "M"],
        "usine": ["FR-01", "ES-01", "FR-01", "ES-01"],
        "Air temperature [K]": [300.0, 299.0, 301.5, 300.0],
        "Process temperature [K]": [310.0, 308.5, 312.0, 310.0],
        "Rotational speed [rpm]": [1500, 1400, 1600, 1500],
        "Torque [Nm]": [40.0, 35.0, 55.0, 40.0],
        "Tool wear [min]": [10, 120, 210, 10],
        "Machine failure": [0, 0, 1, 0],
    })


@pytest.fixture
def piece_valide() -> dict:
    return {
        "type_produit": "M",
        "usine": "FR-01",
        "air_temperature_k": 300.2,
        "process_temperature_k": 310.5,
        "rotational_speed_rpm": 1420,
        "torque_nm": 48.6,
        "tool_wear_min": 212,
    }


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from api.main import app
    return TestClient(app)
