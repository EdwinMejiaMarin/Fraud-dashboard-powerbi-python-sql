"""Pruebas de humo del dashboard Streamlit (ejecuta las cuatro páginas con AppTest)."""
from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app" / "dashboard.py"


@pytest.fixture(scope="module")
def app() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    return at


def test_dashboard_arranca_sin_excepciones(app: AppTest):
    assert not app.exception
    assert len(app.metric) == 8


@pytest.mark.parametrize(
    "pagina",
    ["Resumen ejecutivo", "Patrones de fraude", "Modelo predictivo", "Datos y metodología"],
)
def test_dashboard_paginas(app: AppTest, pagina: str):
    app.radio(key="pagina").set_value(pagina).run()
    assert not app.exception, [str(e.value) for e in app.exception]
    if pagina == "Modelo predictivo":
        assert len(app.metric) == 8
        assert len(app.dataframe) >= 2
    elif pagina == "Datos y metodología":
        assert len(app.markdown) >= 3
    else:
        assert len(app.get("plotly_chart")) >= 1
