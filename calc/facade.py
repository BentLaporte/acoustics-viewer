"""Façade sound insulation from measurement files, global loudspeaker method (no GUI dependencies).

Per band: D2m = L1,2m - L2 and D2m,nT = D2m + 10 lg(T/T0), T0 = 0,5 s. Rated per ISO 717-1 as
D2m,nT,w (C; Ctr); the Belgian requirement (NBN S 01-400-1 / -3) is on D_Atr = D2m,nT,w + Ctr.

Our method (ISO 16283-3 is not available to us, so the report must not claim it): the outdoor
level L1,2m is recorded walking along the façade at 2 m; L1,2m and L2 may be measured one after
the other. When no reverberation time is measured, T = T0 is assumed (no correction): the
result is then effectively D2m, a deviation the report has to state (`t_assumed`).
Background correction as for airborne sound (ISO 16283-1 9.2): our choice.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .iso16283 import T0, dnt
from .iso717 import BANDS, Rating, airborne_summary
from .levels import LIMIT, background_correction
from .measurements import load_levels_info, load_rt_fallback


@dataclass
class FacadeResult:
    bands: np.ndarray        # 100 ... 3150 Hz
    l1: np.ndarray           # outdoor level 2 m in front of the façade, L1,2m (LZeq)
    l2_raw: np.ndarray       # receiving room level as measured
    lb: np.ndarray           # receiving room background level
    l2: np.ndarray           # receiving room level after background correction
    status: np.ndarray       # ok / corrected / limit per band
    t: np.ndarray            # reverberation time used (T0 everywhere when assumed)
    t_kind: str              # 't30' | 't20' | 'edt' | 'assumed'
    d: np.ndarray            # level difference D2m = L1,2m - L2
    d2mnt: np.ndarray        # standardized level difference D2m,nT (NaN where T missing)
    names: dict              # role -> list of file names
    t_assumed: bool = False  # True: no reverberation time measured, T = T0
    t_counts: np.ndarray | None = None
    info: dict | None = None
    rating: Rating | None = None   # ISO 717-1 rating D2m,nT,w (None if a band is missing)
    c: int | None = None
    ctr: int | None = None
    t20_used: dict = field(default_factory=dict)

    @property
    def n_limit(self) -> int:
        return int(np.sum(self.status == LIMIT))

    @property
    def d_atr(self) -> int | None:
        """D_Atr = D2m,nT,w + Ctr: the quantity of the NBN façade requirement."""
        return None if self.rating is None else self.rating.value + self.ctr

    @property
    def d_a(self) -> int | None:
        """D2m,A = D2m,nT,w + C (NBN requirement for façades on a shared gallery)."""
        return None if self.rating is None else self.rating.value + self.c


def compute_facade(outdoor, receiver, background, rt=None, rt_kind: str = "t30") -> FacadeResult:
    """Read the files and compute levels, correction, D2m and D2m,nT per band.

    Every argument is one path or a list of paths (several files are averaged as for airborne
    sound); a level file may carry a time window ('file.SVL@start-end'). rt=None (or an empty
    list) means no reverberation time was measured: T = T0 in every band.
    """
    l1, i_outdoor = load_levels_info(outdoor)
    l2_raw, i_receiver = load_levels_info(receiver)
    lb, i_background = load_levels_info(background)
    info = {"outdoor": i_outdoor, "receiver": i_receiver, "background": i_background}
    if rt is None or (isinstance(rt, (list, tuple)) and not rt):
        # The assumption makes 10 lg(T/T0) exactly zero, so D2m,nT equals D2m.
        t, t_counts, t20_used, kind, assumed = np.full(len(BANDS), T0), None, {}, "assumed", True
        info["rt"] = []
    else:
        t, t_counts, info["rt"], t20_used = load_rt_fallback(rt, rt_kind)   # T30, else T20
        kind, assumed = rt_kind.lower(), False

    l2, status = background_correction(l2_raw, lb)
    d = l1 - l2
    d2mnt = dnt(l1, l2, t)      # same formula as DnT, with L1,2m as the "source" level
    rating = c = ctr = None
    if np.all(np.isfinite(d2mnt)):
        summary = airborne_summary(d2mnt)       # ISO 717-1: same curve and C / Ctr spectra
        rating, c, ctr = summary["rating"], summary["C"], summary["Ctr"]
    return FacadeResult(
        bands=BANDS.copy(), l1=l1, l2_raw=l2_raw, lb=lb, l2=l2, status=status,
        t=t, t_kind=kind, d=d, d2mnt=d2mnt, t_assumed=assumed,
        names={k: [x.name for x in v] for k, v in info.items()},
        t_counts=t_counts, t20_used=t20_used, info=info, rating=rating, c=c, ctr=ctr)
