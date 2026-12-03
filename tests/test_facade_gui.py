"""Façade measurements in the viewer: overview section, chart tab, dialog, requirements (offscreen)."""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from calc.building import AirborneSituation, FacadeSituation, Project, Room  # noqa: E402

S = Path(__file__).parent.parent / "samples"
OUT, REC, BG = (S / n for n in ("gevelgeluid_bron_L3.SVL", "gevelgeluid_ontvangst_L1.SVL",
                                "gevelgeluid_BG_L2.SVL"))
pytestmark = pytest.mark.skipif(not all(p.exists() for p in (OUT, REC, BG)),
                                reason="façade sample files missing")
MINUS = "−"


@pytest.fixture(scope="module")
def app():
    from PySide6 import QtWidgets
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture()
def page(app, tmp_path):
    from PySide6 import QtCore
    from gui.building_page import BuildingPage
    return BuildingPage(QtCore.QSettings(str(tmp_path / "s.ini"), QtCore.QSettings.IniFormat))


def project(**kw) -> Project:
    room = Room("1.02 living", [], [str(BG)])
    s = FacadeSituation("1.02 living", [str(OUT)], [str(REC)], "front", **kw)
    return Project(name="Test", rooms=[room], facade=[s])


def test_overview_row_and_sections(page):
    page.set_project(project(requirement=31))
    t = page.fac_table
    assert t.rowCount() == 1
    cells = [t.item(0, j).text() for j in range(1, 8)]
    assert cells == ["front → 1.02 living", "37", f"{MINUS}2", f"{MINUS}6",
                     "D_Atr = 31", "≥ 31 dB", "Complies (+0 dB)"]
    assert "T0" in t.item(0, 8).text()                                # the remark is visible
    assert page.sections["facade"].isVisibleTo(page)
    assert not page.sections["airborne"].isVisibleTo(page)            # hidden when empty
    assert page.tabs.isTabVisible(page.tabs.indexOf(page.fac_curves))
    assert page.fac_curves.table.columnCount() == 2                   # band + one curve
    assert page.meas_table.item(0, 1).text() == "≥ 31 dB"


def test_facade_tab_hidden_without_facades(page):
    page.set_project(Project(rooms=[Room("A"), Room("B")],
                             airborne=[AirborneSituation("A", "B")]))
    assert not page.tabs.isTabVisible(page.tabs.indexOf(page.fac_curves))
    assert not page.sections["facade"].isVisibleTo(page)


def test_untick_hides_the_curve(page):
    from PySide6 import QtCore
    page.set_project(project())
    page.fac_table.item(0, 0).setCheckState(QtCore.Qt.Unchecked)
    assert page.fac_curves.table.columnCount() == 1


def test_dialog_edits_a_measurement(app, tmp_path):
    from PySide6 import QtCore
    from gui.building_dialogs import FacadeDialog
    settings = QtCore.QSettings(str(tmp_path / "s.ini"), QtCore.QSettings.IniFormat)
    p = project(requirement=33, basis="wc", comment="window 2")
    dlg = FacadeDialog(p, settings, [], p.facade[0])
    assert dlg.situation() == p.facade[0]                             # unchanged round trip
    assert "facade front to 1.02 living (window 2)" in dlg.preview.text()
    assert dlg.requirement.label.text() == "D2m,nT,w + C ≥"
    dlg.basis.setCurrentIndex(dlg.basis.findData("wctr"))
    assert dlg.requirement.label.text() == "D2m,nT,w + Ctr ≥"   # follows the basis
    dlg.facade.setText("garden side")
    assert dlg.situation().facade == "garden side" and dlg.situation().basis == "wctr"


def test_new_dialog_defaults_to_d_atr(app, tmp_path):
    from PySide6 import QtCore
    from gui.building_dialogs import FacadeDialog
    settings = QtCore.QSettings(str(tmp_path / "s.ini"), QtCore.QSettings.IniFormat)
    dlg = FacadeDialog(project(), settings, ["facade front to 1.02 living"])
    assert dlg.basis.currentData() == "wctr" and dlg.requirement.value() is None
    dlg.receiver.set_value("1.02 living")
    dlg.facade.setText("front")
    shown = []
    from PySide6 import QtWidgets
    orig = QtWidgets.QMessageBox.warning
    QtWidgets.QMessageBox.warning = lambda *a, **k: shown.append(a[2])
    try:
        dlg.accept()                                                  # name already taken
    finally:
        QtWidgets.QMessageBox.warning = orig
    assert shown and "already a measurement" in shown[0]


def test_add_measurement_through_the_page(page, monkeypatch):
    import gui.building_page as bp
    page.set_project(project())

    class FakeDialog:
        def __init__(self, project, settings, taken, situation=None, parent=None):
            self.taken = taken

        def exec(self):
            return True

        def situation(self):
            return FacadeSituation("1.02 living", [str(OUT)], [str(REC)], "garden side",
                                   requirement=36, basis="wc")

    monkeypatch.setattr(bp, "FacadeDialog", FakeDialog)
    page.add_measurement("facade")
    assert page.fac_table.rowCount() == 2
    assert page.fac_table.item(1, 5).text() == "D2m,A = 35"
    assert page.fac_table.item(1, 7).text().startswith("Complies within tolerance")   # 3 dB
    assert page.dirty


def test_set_requirement_for_facades(page, monkeypatch):
    import gui.building_page as bp
    page.set_project(project())
    seen = {}

    class FakeRequirements:
        def __init__(self, project, n_air, n_imp, n_ins, n_facade=0, parent=None):
            n_fac = n_facade
            seen["n"] = (n_air, n_imp, n_ins, n_fac)

        def exec(self):
            return True

        def values(self):
            return {"facade": 30}

    monkeypatch.setattr(bp, "RequirementsDialog", FakeRequirements)
    page.meas_table.selectRow(0)
    page.set_requirements()
    assert seen["n"] == (0, 0, 0, 1)
    assert page.project.facade[0].requirement == 30


def test_requirements_dialog_has_a_facade_row(app):
    from gui.building_dialogs import RequirementsDialog
    dlg = RequirementsDialog(project(), 0, 0, 0, 2)
    check, spin = dlg.rows["facade"]
    assert check.text() == "2 façade:" and spin.label.text().endswith("≥")


def test_room_rename_keeps_the_facade(page, monkeypatch):
    import gui.building_page as bp
    page.set_project(project())

    class FakeDialog:
        def __init__(self, settings, taken, room=None, parent=None):
            self.old = room

        def exec(self):
            return True

        def room(self):
            return Room("1.02 renamed", self.old.rt_files, self.old.background_files)

    monkeypatch.setattr(bp, "RoomDialog", FakeDialog)
    assert page.users_of("1.02 living") == ["facade front to 1.02 living"]
    page.rooms_table.selectRow(0)
    page.edit_room()
    assert page.project.facade[0].receiver_room == "1.02 renamed"
    assert page.fac_table.item(0, 2).text() == "37"                   # still evaluates
