"""PDF report with façade measurements: first page, notes, overview, measurement page, and
the honest wording (no ISO 16283-3 claim, the T = T0 deviation always stated)."""
import datetime as dt
from pathlib import Path

import pytest

pypdf = pytest.importorskip("pypdf")
pytest.importorskip("reportlab")
pytest.importorskip("matplotlib")

from calc.building import (AirborneSituation, FacadeSituation, Project, Room,  # noqa: E402
                           evaluate_project)
from export import report_text as T  # noqa: E402
from export.pdf_report import ReportOptions, build_pdf_report, mk, shown_terms  # noqa: E402

S = Path(__file__).parent.parent / "samples"
OUT, REC, BG = (S / n for n in ("gevelgeluid_bron_L3.SVL", "gevelgeluid_ontvangst_L1.SVL",
                                "gevelgeluid_BG_L2.SVL"))
RT = S / "ontvangstruimte_RT_L11.SVL"
needs_samples = pytest.mark.skipif(not all(p.exists() for p in (OUT, REC, BG)),
                                   reason="façade sample files missing")
DATE = dt.date(2026, 12, 3)


def project(rt=(), volume=None, **kw) -> Project:
    room = Room("1.02 woonkamer", [str(p) for p in rt], [str(BG)], volume=volume)
    p = Project(name="Gevel", rooms=[room])
    p.facade = [FacadeSituation("1.02 woonkamer", [str(OUT)], [str(REC)], "voorgevel",
                                requirement=31, **kw)]
    return p


def build(p, tmp_path, **options):
    out = build_pdf_report(p, evaluate_project(p), tmp_path / "r.pdf",
                           ReportOptions(date=DATE, **options))
    reader = pypdf.PdfReader(str(out))
    return [" ".join(page.extract_text().split()) for page in reader.pages]


def flat(text: str) -> str:
    return " ".join(text.split())


@needs_samples
def test_first_page_names_the_method_not_iso_16283_3(tmp_path):
    pages = build(project(), tmp_path)
    first, text = pages[0], " ".join(pages)
    assert "16283-3" not in text                                  # Bent does not have it
    assert "Gevelgeluidisolatie: veldmeting met een luidspreker als geluidbron" in first
    assert flat(T.METHOD_FACADE_T0) in first                      # the deviation, with the method
    assert flat(T.RT_FACADE_ASSUMED) in first and "T30 (RT30)" not in first
    assert "gevelgeluid: D2m,nT,w + Ctr" in first                 # what is checked
    assert "1 meting (1 gevelgeluid)" in first
    assert "D2m,nT,w + Ctr ≥ 31 dB" in first and "Voldoet" in first


@needs_samples
def test_notes_explain_the_quantity_method_and_deviation(tmp_path):
    first = build(project(), tmp_path)[0]
    assert "gewogen gestandaardiseerde gevelgeluidisolatie" in first
    assert "langs de gevel te lopen" in first and "na elkaar gemeten" in first
    assert flat(T.NOTE_FACADE_T0)[:60] in first
    assert "Gevelgeluidisolatieresultaten moeten minstens" in first
    assert "De marge is het verschil" in first                    # also without airborne
    assert "C en Ctr zijn spectrumaanpassingstermen" in first


@needs_samples
def test_tolerance_note_and_box(tmp_path):
    pages = build(project(volume=20.0, basis="wc"), tmp_path)    # D2m,A 35 vs 31: complies
    text = " ".join(pages)
    assert "bijlage F.3" in pages[0] and "tolerantie 5 dB (ruimte < 25 m³)" in text


@needs_samples
def test_measurement_page(tmp_path):
    pages = build(project(), tmp_path)
    page = next(p for p in pages if p.startswith("Gevelgeluid voorgevel naar 1.02 woonkamer"))
    assert "D2m,nT,w (C; Ctr) = 37 (−2; −6) dB" in page
    assert "DAtr = D2m,nT,w + Ctr = 31 dB" in page                # subscripts flatten in the text
    assert "T = T0 = 0,5 s (aangenomen, niet gemeten)" in page
    assert "L1,2m" in page and "D2m,nT" in page                   # band table headers
    assert "Veldmeting met een luidspreker als geluidbron (globale methode)" in page
    assert "nagalmtijd niet gemeten: T = T0 = 0,5 s aangenomen (resultaat is D2m)" in page
    curves = next(p for p in pages if p.startswith("Gevelgeluid: D2m,nT per band"))
    assert "voorgevel → 1.02 woonkamer" in curves


@needs_samples
@pytest.mark.skipif(not RT.exists(), reason="sample files missing")
def test_with_reverberation_time_no_deviation(tmp_path):
    pages = build(project(rt=[RT]), tmp_path)
    text = " ".join(pages)
    assert "aangenomen" not in text and "Afwijking" not in text
    assert "T30 (RT30)" in pages[0] and "T = T30" in text


@needs_samples
def test_with_airborne_the_term_sentence_is_said_once(tmp_path):
    p = project()
    p.rooms += [Room("A"), Room("B", [str(RT)], [str(S / "ontvangstruimte_BG_L20.SVL")])]
    p.airborne = [AirborneSituation("A", "B", [str(S / "luchtgeluid_bron_L2.SVL")],
                                    [str(S / "luchtgeluid_ontvangst_L2.SVL")], requirement=54)]
    if not all(Path(f).exists() for f in (RT, *p.airborne[0].source_files)):
        pytest.skip("sample files missing")
    first = build(p, tmp_path)[0]
    assert first.count("spectrumaanpassingstermen") == 1
    assert "Voor gevelgeluidisolatie wordt geen meetonzekerheid vermeld." in first


@needs_samples
def test_terms_follow_the_basis_per_measurement(tmp_path):
    options = ReportOptions(term_c=False, term_ctr=False)
    p = project()                                                 # basis D_Atr: Ctr stays
    assert shown_terms(options, p, evaluate_project(p), "facade") == {"ctr"}
    p = project(basis="wc")
    assert shown_terms(options, p, evaluate_project(p), "facade") == {"c"}


def test_symbols_get_subscripts():
    assert mk("D2m,nT,w") == "D<sub>2m,nT,w</sub>"
    assert mk("D_Atr = D2m,nT,w + Ctr") == "D<sub>Atr</sub> = D<sub>2m,nT,w</sub> + C<sub>tr</sub>"
    assert mk("L1,2m") == "L<sub>1,2m</sub>" and mk("D2m,A") == "D<sub>2m,A</sub>"
    assert mk("D2m") == "D<sub>2m</sub>"


# --- notes about bands close to the background (limit values) ----------------------------
def test_limit_effect_names_the_kinds_in_the_note():
    assert T.limit_effect({"airborne", "impact"}) == \
        "het luchtgeluidresultaat te laag of het contactgeluidresultaat te hoog"   # as before
    assert T.limit_effect({"facade"}) == "het gevelgeluidresultaat te laag"
    assert T.limit_effect({"airborne", "facade", "impact"}) == \
        "het luchtgeluid- of gevelgeluidresultaat te laag of het contactgeluidresultaat te hoog"


def _fake(status, requirement, kind):
    from types import SimpleNamespace as NS
    return NS(kind=kind, ok=True, requirement=requirement, check=NS(status=status),
              uncertainty=None, tolerance=0, basis="wctr",
              result=NS(n_limit=2, t_assumed=False,
                        names={"receiver": ["B.SVL"], "background": ["C.SVL"]}))


def _note_texts(evs, options):
    from export.pdf_report import _notes, styles
    return " ".join(getattr(f, "text", "") for f in _notes(evs, Project(name="x"), options, styles()))


def test_limit_notes_mention_facades():
    on, off = ReportOptions(), ReportOptions(requirements=False)
    text = _note_texts([_fake("inconclusive", 31, "facade")], on)
    assert "Niet conclusief: een of meer tertsbanden" in text
    assert "het gevelgeluidresultaat te laag kan uitvallen" in text
    assert "contactgeluid" not in text.split("Niet conclusief")[1]    # only the kinds concerned
    text = _note_texts([_fake("none", None, "facade"), _fake("complies", 50, "airborne")], off)
    assert "Ze kunnen het luchtgeluid- of gevelgeluidresultaat te laag doen uitvallen." in text
    text = _note_texts([_fake("complies", 31, "facade")], on)          # a reliable pass
    assert "niet be\u00efnvloed" in text
