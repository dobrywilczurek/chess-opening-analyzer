import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from opening_analyzer.evaluation.decompose import Decomposition
from opening_analyzer.ui.decomposition_panel import DecompositionPanel


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def make() -> Decomposition:
    groups = {"material": 7.0, "activity": -19.0, "king_safety": 5.0, "structure": 0.0, "other": -11.0}
    return Decomposition(phase=128, groups=groups, terms={}, classical_cp=-9.0)


def test_show_and_clear(app) -> None:
    panel = DecompositionPanel()
    panel.show_decomposition(make(), reference_cp=39)
    assert "niewyjaśnione: +57 cp" in panel.info.text()
    assert panel._bars is not None
    panel.clear()
    assert panel._bars is None


def test_without_reference(app) -> None:
    panel = DecompositionPanel()
    panel.show_decomposition(make(), reference_cp=None)
    assert "17.1" not in panel.info.text()