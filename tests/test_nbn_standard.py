"""The Belgian standard of a project (NBN S 01-400-1:2022 or -3:2026): the report cites only
the chosen part; it is saved in the project file and the CLI can override it for one run."""
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from calc import cli
from calc.building import Project, project_from_dict, project_to_dict, save_project
from calc.nbn import DEFAULT_STANDARD, STANDARDS
from export import report_text as T


def test_default_and_project_file(tmp_path):
    assert Project().nbn_standard == DEFAULT_STANDARD == "1"
    p = Project(name="x", nbn_standard="3")
    d = project_to_dict(p, tmp_path)
    assert d["nbn_standard"] == "3" and d["schema"] == 2
    assert project_from_dict(d, tmp_path).nbn_standard == "3"
    del d["nbn_standard"]                                   # older files: part 1, as before
    assert project_from_dict(d, tmp_path).nbn_standard == "1"
    d["nbn_standard"] = "2"                                 # the draft is not implemented
    assert project_from_dict(d, tmp_path).nbn_standard == "1"


def test_every_nbn_text_fills_in_for_both_parts():
    texts = [T.METHOD[k] for k in T.METHOD] + [
        T.METHOD_INSTALLATION_FORMULAS, T.NOTE_UNCERTAINTY_CHECK_NBN, T.NOTE_TOLERANCE,
        T.NOTE_TOLERANCE_FACADE, T.NOTE_INSTALLATION, T.NOTE_FACADE]
    for std in STANDARDS:
        other = "-1" if std == "3" else "-3"
        for text in texts:
            filled = T.nbn_text(text, std)
            assert "{" not in filled and f"01-400{other}" not in filled
            assert "01-400-2" not in filled


def test_tolerance_notes_cite_the_chosen_part():
    assert "NBN S 01-400-3:2026 (5.2, 6.2 en 8.4)" in T.nbn_text(T.NOTE_TOLERANCE, "3")
    assert "NBN S 01-400-1:2022 (5.4, 6.4 en 8.4)" in T.nbn_text(T.NOTE_TOLERANCE, "1")
    assert "(NBN S 01-400-3:2026, bijlage M.3)" in T.nbn_text(T.NOTE_TOLERANCE_FACADE, "3")
    assert "(NBN S 01-400-1:2022, bijlage F.3)" in T.nbn_text(T.NOTE_TOLERANCE_FACADE, "1")


def _fake(kind, basis="wctr"):
    return NS(kind=kind, ok=True, requirement=31, check=NS(status="complies"),
              uncertainty=None, tolerance=3, basis=basis,
              result=NS(n_limit=0, t_assumed=False, method="direct",
                        names={"receiver": ["B.SVL"]}))


def _notes(evs, standard):
    pytest.importorskip("reportlab")
    from export.pdf_report import ReportOptions, _notes, styles
    project = Project(name="x", nbn_standard=standard)
    return " ".join(getattr(f, "text", "") for f in _notes(evs, project, ReportOptions(), styles()))


def test_notes_follow_the_project():
    text = _notes([_fake("facade"), _fake("installation")], "3")
    assert "NBN S 01-400-3" in text and "NBN S 01-400-1" not in text
    text = _notes([_fake("facade")], "1")
    assert "NBN S 01-400-1" in text and "NBN S 01-400-3" not in text


def test_gallery_sentence_only_for_a_facade_checked_on_d2m_a():
    assert "gemeenschappelijke gang" not in _notes([_fake("facade")], "3")
    assert "gemeenschappelijke gang" in _notes([_fake("facade", basis="wc")], "3")


def test_method_lines_cite_the_chosen_part():
    pytest.importorskip("reportlab")
    from export.pdf_report import ReportOptions, method_lines
    inst = _fake("installation")
    assert method_lines([inst], ReportOptions(), "3") == [T.nbn_text(T.METHOD["installation"], "3")]
    assert "NBN S 01-400-3:2026" in method_lines([inst], ReportOptions(), "3")[0]


def test_cli_json_and_override(capsys, tmp_path):
    path = tmp_path / "p.json"
    save_project(Project(name="x", nbn_standard="3"), path)
    assert cli.main(["building", str(path), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["nbn_standard"] == "NBN S 01-400-3:2026"
    assert cli.main(["building", str(path), "--format", "json", "--nbn-standard", "1"]) == 0
    assert json.loads(capsys.readouterr().out)["nbn_standard"] == "NBN S 01-400-1:2022"
    assert json.loads(Path(path).read_text(encoding="utf-8"))["nbn_standard"] == "3"   # unchanged
