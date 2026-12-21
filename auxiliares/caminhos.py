"""Recursos do plugin e cache por usuário."""
from pathlib import Path
from qgis.PyQt.QtCore import QStandardPaths

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "data"


def cache():
    return (
        Path(
            QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.CacheLocation
            )
        )
        / "GeoINCRA"
        / "incra-brasil"
    )
