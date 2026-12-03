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
