# SVL Viewer – instructions for Claude Code

@AGENTS.md

The file above (AGENTS.md) holds the repository map, the commands and the hard rules. This file
adds the project background, the working agreements and the current status.

## Project in one paragraph

Python program that reads Svantek `.SVL` files (SV 977D and SV 977C), calculates building acoustic
ratings and shows them in a viewer: airborne DnT,w + C (ISO 717-1) and impact L'nT,w + CI
(ISO 717-2), for a whole building with several source and receiver rooms in one graph and one
table. It replaces old software that is no longer available, so there is **no reference result
to compare against yet**. Owner: Bent, acoustics engineer at SonIQ. Output goes to clients.

## How to work with Bent

* Conversation in **English**. Client-facing output (the PDF report) is in **Dutch**.
* Bent wants to grow as a programmer: **explain the code while you write it** (why, not only
  what). Short explanations next to the change, not a lecture.
* Strong eye for **user experience**: the design of the viewer matters, not only the numbers.
* **Acoustic correctness is checked against ISO 717-1 and ISO 717-2.** Flag any deviation from
  the standard explicitly, and say it when something is a choice rather than the standard.
* Bent likes **exact git commands** (add, commit, push) each time. Do not commit or push
  without being asked; propose the commit message and the commands.
* Add a test with every behaviour change and keep the suite green (`python -m pytest -q`).

## Run on this laptop (Windows, from the project folder)

```
.\.venv\Scripts\python -m gui                                  # the viewer
.\.venv\Scripts\python -m gui --project "projects\X\X.json"    # the viewer with a project
.\.venv\Scripts\python -m pytest -q                            # the tests
```

From Git Bash use forward slashes (`.venv/Scripts/python -m gui`). Or activate first with
`.\.venv\Scripts\Activate.ps1`, then `python -m gui`.

## Settled decisions (do not revisit unless Bent asks)

* ISO 717 reference curves and C/Ctr spectra: checked by Bent, correct in the code.
* C_I energy sum uses 100-2500 Hz (ISO 717-2 clause A.2.1). Bent believes the bare-floor
  example in Annex C (result -10) is wrong; the Annex C numbers stay in the tests anyway.
* Extended frequency range terms: not needed for now.
* Report switches are one registry (`TOGGLES` in `export/report_options.py`), remembered per
  project (key `report_options`, schema stays 2). Requirements off removes everything about
  requirements everywhere. To add a switch: one `Toggle(...)`, one field in `ReportOptions`,
  use `options.<key>` in `pdf_report.py`.
* Installation noise (`calc/iso10052.py`, `calc/installation.py`): ISO 10052:2021 as used by
  NBN S 01-400-1:2022 4.4. LAeq,nT for stationary, LAFmax,nT for transient installations;
  LAFmax = profile 1 (A, Fast) of the 977, checked against SvanPC++. No background correction
  (ISO 10052 6.2.1), only the 6 dB check. Whole dB, halves up. Bent's choices: octave T =
  arithmetic mean of the three thirds; per band T30, else T20 (say so in output); the
  integrated (walking) method is allowed and marked as a deviation from 6.3.4. Our choice:
  background check of LAFmax against the background LAeq. ISO 16032 not available yet.
* Verdict = NBN S 01-400-1:2022 in-situ tolerance (5.4, 6.4, 8.4; `calc/nbn.py`): airborne and
  impact 2 dB, installation 1 dB; 4 / 3 dB for receiving rooms < 25 m3 that are not bedrooms;
  unknown volume = normal tolerance. A pass only thanks to the tolerance is its own status
  `tolerance` ("Voldoet binnen tolerantie", olive green). Project switch `nbn_tolerance`
  (default on); rooms carry `volume` and `bedroom`. Single-measurement CLI commands are strict.
  NBN S 01-400-3:2026 has the same numbers; the schools draft (-2) is not implemented.
* The project chooses which part the report cites (`Project.nbn_standard`, "1" or "3", default
  "1"; Bent, 3 Dec 2026): "Belgian standard" in the export dialog, `--nbn-standard` on the CLI.
  Only the wording changes (`{nbn}`, `{clauses}`, `{annex}` in `report_text.py`, filled by
  `nbn_text`); the report never cites the other part or -2. Clauses cited for -3: 5.2, 6.2,
  8.4 and annex M.3 (to be checked by Bent).
* Seconds the instrument marked (record flag 1, probably overload, meaning unverified) are left
  out of every level calculation and named in the remarks (Bent, Oct 2026; Himpe L1). Airborne
  and impact use T30, else T20 per band and file where T30 is missing (as installation noise);
  remark "T20 used at ... Hz" and the first page says "T20 waar T30 ontbreekt".
* Installation noise verdict (our rule, not the standard): a failure within 6 dB of the
  background is `inconclusive` only if it could still comply with the background energy
  subtracted (`InstallationResult.fails_anyway`, LAeq only); otherwise `fails`, with the remark
  "at least N dB". The reported value stays uncorrected.
* Background files may carry a time window, stored as `file.SVL@start-end` (the CLI syntax of
  installation recordings; `calc.measurements.as_recordings`); every level file on the command
  line accepts it. Viewer: "Window..." next to the background files. Remark "only 0-4 s used".
* A room may use reverberation time files of another room (`Room.rt_from`, free text): a
  deviation, named in the remarks and always on the first page.
* Measurement uncertainty ISO 12999-1:2020 (`calc/iso12999.py`): situation B, k = 1 (Bent's
  choice), U of the compared value, shown in the report (switch `uncertainty`), NOT used in the
  verdict (the NBN tolerance is the Belgian decision rule). None for installation noise.
* Report switch `measurement_remarks` (remarks column + per-page remarks). Off keeps what the
  standards require: limit values (ISO 16283 cl. 14) via the band tables, overestimated
  installation noise (ISO 10052 6.2.1) in its result box, and when those pages/tables are off
  too the notes name the measurements (`_remark_fallbacks` in `pdf_report.py`).
* Report switch `measurement_files` (the file list on measurement pages) is OFF by default
  (Bent: keeps a measurement on one page; no standard asks for file names). `file_dates` only
  applies with it (greyed out in the dialog). CLI: `--measurement-files` switches it on; a
  switch with default off gets a `--<name>` flag instead of `--no-<name>`.
* Measurement-page chart: no unshifted reference curve and no title (the rating is in the
  result box); axis ends on 5 dB, grid every 10 dB; ISO scale kept. Band table + caption are
  one KeepTogether. Checked on KPW (33 -> 26 pages, all on one page) and Centrimo (one bare
  floor with a 65 dB span still needs two pages: the table moves whole).
* House style of the report (Bent, 3 Dec 2026, option B): colours #171717 / #FFBA00 with greys
  #555555 / #BDBDBD / #E8E8E8 in `pdf_report.py` (verdict colours unchanged: they carry
  meaning); title band with yellow title, white project name and white logo on page 1; dark
  footer strip with "SonIQ" in yellow on every page; no logo on later pages (it would be
  < 2 cm). Name, logos and TT Norms come from the local brand folder
  (`~/.acoustics-viewer/brand`, `export/brand.py`), never the public repo. TT Norms .otf was
  converted to .ttf with `python -m export.brand convert` (the licence allows it, Bent); the
  converter removes TT Norms' Apple `morx` table, whose st / ct joins matplotlib 3.11 drew in
  chart titles. TT Norms has no arrow: missing characters are set in DejaVu (`with_fallback`).
  Tests never use the local brand folder (`tests/conftest.py`).
* Dutch wording lives only in `export/report_text.py`. Bent's terms: hamerklopmachine (tapping
  machine), bronruimte (source room, also for impact), ontvangstruimte (receiving room, also for
  impact), tertsband, achtergrondgeluiddrukniveau, geluiddrukniveaus.

## Sample files (not in the repo, never commit)

Real `.SVL` files live in `samples/` (git-ignored); `samples/README.md` lists them. Names are
`<type>_<role>_L<number>`: type = luchtgeluid, contactgeluid, installatiegeluid, ontvangstruimte
(shared by airborne and impact), parser or 977C; role = bron, ontvangst, BG (background), RT
(reverberation); L<number> = the original file number of the instrument. Tests that need missing
files skip. All of them are present on this laptop (Windows). SvanPC++ reference values are
hard-coded in the tests, so no CSV files are needed.

## Status (3 Dec 2026)

All six roadmap steps exist: band spectra, rating curve with deviations, impact + C_I, averaging
over several files, whole-building comparison, Dutch PDF report with switches, command line.
Work happens on `main` (feature branches are merged and deleted; installation noise and façade
were merged on 3 Dec 2026). Façade sound insulation: see open item 6.
Installation noise is in the calculation, CLI, building project,
viewer (dialog with level history: drag the time window; third overview section, hidden when
empty) and report (section, page per measurement, switch `integrated_method_note`). The report
title is now "Geluidsmetingen" (Bent's choice). Development moved from Cowork (Linux) to Claude
Code on Windows; tests must pass on both, so compare paths as `Path` objects, not strings.
Last test run (3 Dec 2026, Windows, `.venv` Python 3.13): 354 passed, 1 skipped.
Bent has the texts of NBN S 01-400-1:2022, NBN S 01-400-3:2026, the NBN S 01-400-2 draft (2012)
and ISO 12999-1/-2:2020. Open from NBN S 01-400-1 8.2 (not done, needs Bent): installation noise
may be background-corrected when it fails (max -2.2 dB, then an upper limit) and gets +5 dB for
a tonal character; our settled choice is no correction.

Parked by Bent: transient installations (no sample yet; LAFmax only checked on a stationary
file) and the engineering method ISO 16032.

Open items, in rough order:

00. Report per the standards' "expression of results" / "test report" clauses (Bent has the texts
   of ISO 717-1/-2:2020, ISO 16283-1:2014, ISO 16283-2:2020, ISO 10052:2021). Done: band values
   to 0,1 dB half up before rating (717 4.4 fn 1) and background correction thresholds on levels
   to 0,1 dB (16283 9.2: <= 6 dB limit, 6-10 formula, >= 10 none); first page names the
   standards with years, "veldmeting, ingenieursmethode" (controlemethode for 10052), "berekend
   uit tertsbandwaarden" (`METHOD` in report_text) and the test dates (also with file dates
   off); band charts at 5 mm per 1/3 octave and 20 mm per 10 dB (16283 cl. 12, `charts.band_figure`,
   shown at their own size; room photos sit under the legend so a measurement stays on one
   page); limit values as ">=45,3" / "<=45,3" on the detail page (comparison table: shading
   + caption, no room for the sign). To do (needs Bent): organisation name and client
   address; room volumes (nearest m3); construction / arrangement / impact source text;
   installation operating conditions and corner position (10052 cl. 8); uncertainty per
   ISO 12999-1 later (not available). Manual scanning (walking) is a standard method in
   ISO 16283 7.5, a deviation only for installation noise (10052 6.3.4).
0. Bent to review the installation noise Dutch wording (`report_text.py`: METHOD_TEXT,
   NOTE_INSTALLATION, note translations) and the viewer dialog.
1. Excel export of the building comparison (reuse the switches registry).
2. End-to-end hand check of one real airborne and one real impact measurement against an
   independent calculation (Bent will do this later).
3. Viewer UX review with screenshots (samples are now available); the export dialog is about
   800 px tall (one more switch now), check it on the smallest laptop screen. Screenshots:
   offscreen Qt needs `QT_QPA_FONTDIR=C:/Windows/Fonts`, otherwise all text is boxes.
4. Bent to review the Dutch terms in the report; band headers "1,25k" / "3,15k" wrap onto two
   lines in the per-band table.
5. Optional: language switch (Dutch / English) for the report.
6. Façade sound insulation (gevelgeluidisolatie), GitHub issue #1, implemented and closed
   3 Dec 2026 (the repo is public: no standard text in issues). Bent's choices (3 Dec 2026): global loudspeaker method, no element
   method; L1,2m recorded by walking along the façade at 2 m for about 30 s; rating
   D2m,nT,w (C; Ctr) per ISO 717-1, verdict on D_Atr = D2m,nT,w + Ctr; the required D_Atr is an
   input per measurement (Bent sets it in the study from LA,day / LA,night and the minimum; no
   calculation in the program). No reverberation time is measured: T = T0 is assumed, so no
   correction (a deviation the report must state: the result is effectively D2m). Bent does not
   have ISO 16283-3, so the report must NOT claim it; describe the method instead. Background
   correction: same rule as airborne (16283-1 9.2), our choice. NBN S 01-400-3:2026 (Bent sent
   it; non-residential): 7.1 (measure per 16283-3, loudspeaker method recommended, openings
   closed, vents at design flow), Table 11 (requirement), Annex M.3 (in-situ tolerance 3 dB,
   5 dB for receiving rooms < 25 m3 that are not bedrooms: NOT the 2 / 4 dB of airborne).
   NBN S 01-400-1:2022 Annex F.3 has the same 3 / 5 dB (value rounded to whole dB first), so
   `calc/nbn.py` gets `"facade": 3` and the existing small-room rule gives the 5 dB. The -2
   draft (F.2, schools) says 3 dB without the small-room rule; -2 is not implemented.
   L1,2m and L2 are measured one after the other (Bent: simultaneous is not always possible);
   -1 and -3 only recommend simultaneous measurement, so this is NOT a deviation. Samples:
   `gevelgeluid_bron_L3`, `gevelgeluid_ontvangst_L1`, `gevelgeluid_BG_L2` (16 Nov 2026);
   D2m,w (C; Ctr) = 37 (-2; -6), D_Atr = 31 dB. Done: `calc/facade.py` (`compute_facade`, rt
   optional: None = T0 assumed, `t_assumed`), `"facade": 3` in `calc/nbn.py`, `tests/test_facade.py`.
   CLI `python -m calc facade` (--rt optional, --basis default wctr = D_Atr; JSON kind
   `facade` in docs/cli.md); `Evaluated` knows kind `facade` (`higher_is_better`, `FACADE_BASES`).
   Building project: `FacadeSituation` (receiver room, outdoor/receiver files, `facade` label =
   not a room, `basis` per measurement, default wctr: our choice, street and gallery façades in
   one building), key `"facade"` in the project file (schema 2), last in KINDS order; uses the
   room's RT files when there, else T0; NBN tolerance 3 / 5 dB. Viewer: "Add façade..."
   (`FacadeDialog`: façade label, receiving room, comment, basis, requirement, outdoor and
   receiver files), fourth overview section (hidden when empty; "Compared" column with the NBN
   short names D_Atr / D2m,A, `FACADE_SHORT` in calc/building.py), tab "Façade: D2m,nT per
   band" only when there are façades, Set requirement has a façade row. PDF report: section
   "Gevelgeluidisolatie" (requirement cell names the basis), bars, D2m,nT curves, measurement
   page like airborne (FACADE_HEAD, line "D_Atr = D2m,nT,w + Ctr = 31 dB", T = T0 line). Method
   line DESCRIBES the method, never ISO 16283-3; the T = T0 deviation is always stated (method
   line, reverberation time line, note NOTE_FACADE_T0), whatever the switches. Notes: quantity,
   method (walking at 2 m, measured one after the other, background as airborne), tolerance
   F.3, "no uncertainty for façades". Term switches C / Ctr cover façades; a façade's basis
   term is always shown with requirements.
   Uncertainty for façades: None until Bent gives the ISO 12999-1 value for D2m,nT,w (+ Ctr).
   To do (needs Bent): review the Dutch façade wording in `report_text.py` (METHOD["facade"],
   METHOD_FACADE_T0, NOTE_FACADE*, RT_FACADE_ASSUMED, FACADE_HEAD, ROLE_TEXT["outdoor"]); look
   at a real façade report and the viewer (screenshots were offscreen). These stay open
   although issue #1 is closed.
   Limit-value notes (NOTE_LIMIT_* in report_text.py) name the kinds they are about via
   `limit_effect()` ("het luchtgeluid- of gevelgeluidresultaat te laag ..."); airborne +
   impact wording unchanged.
