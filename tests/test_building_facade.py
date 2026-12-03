"""Façade measurements in a building project: names, evaluation, tolerance, saving, CLI,
and that the viewer and the PDF report cope with them before they show them (issue #1)."""
import csv
import io
import json
import os
from pathlib import Path

import pytest

from calc import cli
from calc.building import (T_ASSUMED_NOTE, AirborneSituation, FacadeSituation, Project, Room,
                           evaluate_project, load_project, project_from_dict, project_to_dict,
                           save_project, situation_name)

S = Path(__file__).parent.parent / "samples"
OUT, REC, BG = (S / n for n in ("gevelgeluid_bron_L3.SVL", "gevelgeluid_ontvangst_L1.SVL",
                                "gevelgeluid_BG_L2.SVL"))
RT = S / "ontvangstruimte_RT_L11.SVL"
needs_samples = pytest.mark.skipif(not all(p.exists() for p in (OUT, REC, BG)),
                                   reason="façade sample files missing")


def project(requirement=None, volume=None, bedroom=False, rt=(), **kw) -> Project:
    room = Room("1.02 living", [str(p) for p in rt], [str(BG)], volume=volume, bedroom=bedroom)
    s = FacadeSituation("1.02 living", [str(OUT)], [str(REC)], "front", requirement=requirement, **kw)
    return Project(name="Test", rooms=[room], facade=[s])


def test_name_and_order():
    assert situation_name("facade", "front", "1.02") == "facade front to 1.02"
    assert situation_name("facade", "", "1.02", "window open") == "facade to 1.02 (window open)"
    p = project()
    p.airborne.append(AirborneSituation("1.01", "1.02 living"))
    assert p.situation_names() == ["airborne 1.01 to 1.02 living", "facade front to 1.02 living"]


def test_project_file_roundtrip(tmp_path):
    p = project(requirement=31, basis="wc", comment="no vents")
    d = project_to_dict(p, tmp_path)
    f = d["facade"][0]
    assert (f["facade"], f["basis"], f["requirement"], f["comment"]) == ("front", "wc", 31, "no vents")
    back = project_from_dict(d, tmp_path).facade[0]
    assert back == p.facade[0]
    assert Path(back.outdoor_files[0]) == OUT and Path(back.receiver_files[0]) == REC


def test_file_without_facades_has_no_key_and_bad_basis_falls_back(tmp_path):
    assert "facade" not in project_to_dict(Project(), tmp_path)
    d = project_to_dict(project(), tmp_path)
    d["facade"][0]["basis"] = "nonsense"
    del d["facade"][0]["facade"]
    s = project_from_dict(d, tmp_path).facade[0]
    assert s.basis == "wctr" and s.facade == ""


@needs_samples
def test_evaluation_without_rt_assumes_t0():
    ev, = evaluate_project(project(requirement=31))
    assert ev.ok and ev.kind == "facade" and ev.source_room == "front"
    assert (ev.value, ev.result.c, ev.result.ctr, ev.assessed) == (37, -2, -6, 31)
    assert ev.basis_label == "D2m,nT,w + Ctr" and ev.check.status == "complies"
    assert T_ASSUMED_NOTE in ev.notes and ev.rt_from == ""


@needs_samples
def test_nbn_facade_tolerance():
    ev, = evaluate_project(project(requirement=34))                  # 31 vs 34: within 3 dB
    assert (ev.tolerance, ev.check.status, ev.check.margin) == (3, "tolerance", -3)
    ev, = evaluate_project(project(requirement=35))                  # 4 dB short
    assert ev.check.status == "fails"
    ev, = evaluate_project(project(requirement=35, volume=20.0))     # small room: 5 dB
    assert (ev.tolerance, ev.small_room, ev.check.status) == (5, True, "tolerance")
    ev, = evaluate_project(project(requirement=35, volume=20.0, bedroom=True))
    assert (ev.tolerance, ev.check.status) == (3, "fails")
    p = project(requirement=34)
    p.nbn_tolerance = False
    assert evaluate_project(p)[0].check.status == "fails"


@needs_samples
def test_basis_per_measurement():
    ev, = evaluate_project(project(requirement=35, basis="wc"))      # D2m,A = 37 - 2
    assert ev.assessed == 35 and ev.check.status == "complies"


@needs_samples
@pytest.mark.skipif(not RT.exists(), reason="sample files missing")
def test_room_reverberation_time_is_used_when_there():
    p = project(rt=[RT])
    p.rooms[0].rt_from = "1.03 kitchen"
    ev, = evaluate_project(p)
    assert not ev.result.t_assumed and T_ASSUMED_NOTE not in ev.notes
    assert ev.rt_from == "1.03 kitchen"
    p = project()
    p.rooms[0].rt_from = "1.03 kitchen"                              # no files: nothing borrowed
    assert evaluate_project(p)[0].rt_from == ""


def test_errors_do_not_stop_the_others():
    p = project()
    p.facade.append(FacadeSituation("nowhere", [str(OUT)], [str(REC)]))
    p.facade.append(FacadeSituation("1.02 living", [], [str(REC)], comment="empty"))
    evs = evaluate_project(p)
    assert "receiving room 'nowhere' does not exist" in evs[1].error
    assert "no outdoor level files" in evs[2].error


# ------------------------------------------------------------------ building command
@needs_samples
def test_building_cli_json_text_csv(capsys, tmp_path):
    path = tmp_path / "p.json"
    save_project(project(requirement=34), path)
    assert cli.main(["building", str(path), "--format", "json"]) == 0
    d = json.loads(capsys.readouterr().out)
    m, = d["measurements"]
    assert m["kind"] == "facade" and m["facade"] == "front" and m["result"]["D_Atr_db"] == 31
    assert (m["requirement"]["check"], m["requirement"]["tolerance_db"]) == ("tolerance", 3)
    assert d["summary"]["tolerance"] == 1
    assert {"SV 977D"} == {e["instrument"] for e in d["equipment"]}
    assert "outdoor" in d["equipment"][0]["used_for"]

    cli.main(["building", str(path)])
    out = capsys.readouterr().out
    assert "facade front to 1.02 living" in out and "D2m,nT,w + Ctr >= 34" in out
    assert "Complies within tolerance (-3 dB)" in out

    cli.main(["building", str(path), "--format", "csv"])
    row = next(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert (row["kind"], row["single_number_db"], row["C_or_CI"], row["Ctr"], row["quantity"]) == \
        ("facade", "37", "-2", "-6", "D2m,nT,w")
    assert row["source_or_tapping_room"] == "front"


@needs_samples
def test_pdf_leaves_facades_out_for_now_and_says_so(capsys, tmp_path):
    pytest.importorskip("reportlab")
    path = tmp_path / "p.json"
    save_project(project(requirement=31), path)
    assert cli.main(["building", str(path), "--pdf", str(tmp_path / "r.pdf")]) == 0
    assert "façade measurements are not in the PDF report yet" in capsys.readouterr().err
    assert (tmp_path / "r.pdf").stat().st_size > 0


# ------------------------------------------------------------------ viewer
@needs_samples
def test_viewer_opens_a_project_with_facades(tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from PySide6 import QtCore, QtWidgets
    from gui.building_page import BuildingPage
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = BuildingPage(QtCore.QSettings(str(tmp_path / "s.ini"), QtCore.QSettings.IniFormat))
    p = project(requirement=31)
    page.set_project(p)                                               # no crash
    assert page.meas_table.rowCount() == 1
    assert page.meas_table.item(0, 1).text() == "≥ 31 dB"        # at least, like airborne
    assert page.users_of("1.02 living") == ["facade front to 1.02 living"]
    shown = []
    monkeypatch.setattr(QtWidgets.QMessageBox, "information", lambda *a, **k: shown.append(a[2]))
    page.meas_table.selectRow(0)
    page.edit_measurement()
    assert shown and "cannot be edited in the viewer yet" in shown[0]

    import gui.building_page as bp

    class FakeDialog:                                                 # rename the room
        def __init__(self, settings, taken, room=None, parent=None):
            self.old = room

        def exec(self):
            return True

        def room(self):
            return Room("1.02 renamed", self.old.rt_files, self.old.background_files)

    monkeypatch.setattr(bp, "RoomDialog", FakeDialog)
    page.rooms_table.selectRow(0)
    page.edit_room()
    assert page.project.facade[0].receiver_room == "1.02 renamed"     # the façade follows
