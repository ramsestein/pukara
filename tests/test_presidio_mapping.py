"""Mapeo de entidades de Presidio (no requiere Presidio instalado)."""
from src import presidio


def test_nrp_no_es_un_identificador():
    # NRP = nacionalidad, religión o grupo político; no un número de pasaporte.
    assert presidio.PRESIDIO_TO_UNIFIED["NRP"] == "OTHER"
    assert presidio.PRESIDIO_ES_TO_UNIFIED["NRP"] == "OTHER"
