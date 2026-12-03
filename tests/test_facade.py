"""Façade sound insulation (calc.facade); sample tests skip when the files are missing."""
from pathlib import Path

import numpy as np
import pytest

from calc.facade import compute_facade
from calc.iso16283 import T0

S = Path(__file__).parent.parent / "samples"
OUT, REC, BG = (S / n for n in ("gevelgeluid_bron_L3.SVL", "gevelgeluid_ontvangst_L1.SVL",
                                "gevelgeluid_BG_L2.SVL"))
RT = S / "ontvangstruimte_RT_L11.SVL"      # a reverberation time file of another room
need = pytest.mark.skipif(not all(p.exists() for p in (OUT, REC, BG)), reason="sample files missing")


@need
def test_sample_without_rt_assumes_t0():
    res = compute_facade(OUT, REC, BG)
    assert res.t_assumed and res.t_kind == "assumed"
    assert np.all(res.t == T0)
    assert np.allclose(res.d2mnt, res.d)            # no correction: D2m,nT = D2m
    assert (res.rating.value, res.c, res.ctr) == (37, -2, -6)
    assert res.d_atr == 31 and res.d_a == 35
    assert res.n_limit == 0 and list(res.status).count("corrected") == 4
    assert res.names["rt"] == [] and res.info["rt"] == []


@need
def test_empty_rt_list_is_the_same_as_none():
    assert compute_facade(OUT, REC, BG, rt=[]).t_assumed


@need
@pytest.mark.skipif(not RT.exists(), reason="sample files missing")
def test_measured_rt_corrects_per_band():
    res = compute_facade(OUT, REC, BG, rt=RT)
    assert not res.t_assumed and res.t_kind == "t30"
    assert np.allclose(res.d2mnt, res.d + 10 * np.log10(res.t / T0))
    assert res.rating.value == 41 and res.d_atr == 41 + res.ctr


@need
def test_time_window_on_the_outdoor_file():
    res = compute_facade(f"{OUT}@0-10", REC, BG)
    assert res.info["outdoor"][0].window              # the window is kept for the report
    assert res.rating is not None


# --- command line: python -m calc facade ------------------------------------------------
import json

from calc import cli
from calc.building import Evaluated
from calc.results import evaluated_to_dict


def run(capsys, *argv):
    code = cli.main([str(a) for a in argv])
    out = capsys.readouterr()
    return code, out.out, out.err


def facade_args(*extra):
    return ["facade", "--outdoor", OUT, "--receiver", REC, "--background", BG, *extra]


@need
def test_cli_text_without_rt(capsys):
    code, out, err = run(capsys, *facade_args("--requirement", "31"))
    assert code == 0 and err == ""
    assert "D2m,nT,w = 37 dB   C = -2   Ctr = -6   (D_Atr = D2m,nT,w + Ctr = 31 dB)" in out
    assert "T = T0 = 0.5 s assumed" in out
    assert "Requirement D2m,nT,w + Ctr at least 31 dB: Complies (+0 dB)" in out   # default basis wctr
    assert "  rt " not in out                                   # no empty file line
    assert str(S) not in out                                    # file names only


@need
def test_cli_json(capsys):
    code, out, _ = run(capsys, *facade_args("--requirement", "33", "--format", "json"))
    d = json.loads(out)
    assert d["kind"] == "facade" and d["result"]["quantity"] == "D2m,nT,w"
    assert (d["result"]["single_number_db"], d["result"]["C"], d["result"]["Ctr"]) == (37, -2, -6)
    assert d["result"]["D_Atr_db"] == 31 and d["result"]["reverberation_time_assumed"] is True
    assert d["result"]["reverberation_time_used"] == "assumed"
    req = d["requirement"]
    assert (req["direction"], req["assessed_value_db"], req["check"], req["margin_db"]) == (">=", 31, "fails", -2)
    assert req["tolerance_db"] == 0                               # single command: strict
    assert d["bands"]["reverberation_time_s"] == [0.5] * 16
    assert d["bands"]["level_difference_D2m_db"] == d["bands"]["standardized_level_difference_D2mnT_db"]
    assert d["files"]["rt"] == [] and any("T0" in r for r in d["remarks"])
    assert "facade" in d and "source_room" not in d


@need
def test_cli_basis_strict_and_csv(capsys):
    code, out, _ = run(capsys, *facade_args("--requirement", "36", "--basis", "wc", "--strict"))
    assert code == 1 and "D2m,nT,w + C at least 36 dB" in out    # 37 - 2 = 35 < 36
    code, out, _ = run(capsys, *facade_args("--format", "csv"))
    assert code == 0 and out.splitlines()[0].startswith("band_hz,outdoor_level_L1_2m_db")


@need
@pytest.mark.skipif(not RT.exists(), reason="sample files missing")
def test_cli_with_rt(capsys):
    code, out, _ = run(capsys, *facade_args("--rt", RT, "--format", "json"))
    d = json.loads(out)
    assert d["result"]["reverberation_time_assumed"] is False
    assert d["result"]["reverberation_time_used"] == "t30" and d["files"]["rt"][0]["name"] == RT.name


def test_missing_outdoor_file_is_an_error(capsys, tmp_path):
    code, _, err = run(capsys, "facade", "--outdoor", tmp_path / "nope.SVL", "--receiver", REC,
                       "--background", BG)
    assert code == 2 and "file not found" in err and "(outdoor)" in err


@need
def test_every_facade_json_key_is_documented():
    doc = (Path(__file__).parent.parent / "docs" / "cli.md").read_text(encoding="utf-8")
    ev = Evaluated("facade", "facade", "", "", compute_facade(OUT, REC, BG), requirement=31, basis="wctr")
    d = evaluated_to_dict(ev)
    keys = set(d) | set(d["result"]) | set(d["requirement"]) | set(d["bands"])
    missing = [k for k in sorted(keys) if f"`{k}" not in doc and f".{k}" not in doc]
    assert not missing, f"undocumented keys in docs/cli.md: {missing}"
