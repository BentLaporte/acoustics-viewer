"""All Dutch wording of the PDF report in one place.

Everything the reader of the report sees that is not user data (names, remarks) comes from here
or from the small helpers below, so a wording change never means hunting through the layout
code. Quantity symbols (DnT,w, L'nT,w, C, Ctr, C_I) are international and stay as they are;
`pdf_report.mk` sets their subscripts.

Numbers use a decimal comma ('67,5'), dates are written out in Dutch ('8 oktober 2026').
"""
from __future__ import annotations

import datetime as dt
import re

import numpy as np

MONTHS = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
          "september", "oktober", "november", "december"]

# ----------------------------------------------------------------------------- numbers, dates


def comma(text: str) -> str:
    """'67.5' -> '67,5' (decimal comma). Only for text that is a number or a plain number list."""
    return text.replace(".", ",")


def number(value, nd: int = 1) -> str:
    """A level or time with a decimal comma and a real minus sign; '-' for a missing value."""
    if value is None or not np.isfinite(value):
        return "-"
    value = round(float(value), nd) + 0.0      # + 0.0 turns -0.0 into 0.0: no minus zero
    return comma(f"{value:.{nd}f}").replace("-", "\u2212")


def date_text(d: dt.date) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


# ----------------------------------------------------------------------------- fixed texts
TITLE = "Geluidsmetingen"
DOC_TITLE = "{name} - geluidsmetingen"          # PDF metadata
DOC_SUBJECT = "Geluidsmetingen"
EMPTY = "Er zijn nog geen metingen in dit gebouw."
PAGE_OF = "Pagina {page} van {total}"

FACT_CLIENT, FACT_LOCATION, FACT_AUTHOR = "Opdrachtgever", "Locatie", "Opgesteld door"
FACT_DATE = "Rapportdatum"
FACT_RT = "Gebruikte nagalmtijd"
FACT_TEST_DATE = "Datum van de metingen"
FACT_METHOD = "Meet- en beoordelingsmethode"
PERIOD_TO = "tot en met"

# The Belgian standard of the project (calc.nbn.STANDARDS): the texts below that cite it carry
# {nbn} (with year), {nbn_short} (without), {clauses} (the tolerance clauses) and {annex} (the
# façade tolerance); nbn_text() fills them in. The tolerances are the same in both parts.
NBN = {
    "1": {"nbn": "NBN S 01-400-1:2022", "nbn_short": "NBN S 01-400-1",
          "clauses": "5.4, 6.4 en 8.4", "annex": "bijlage F.3"},
    "3": {"nbn": "NBN S 01-400-3:2026", "nbn_short": "NBN S 01-400-3",
          "clauses": "5.2, 6.2 en 8.4", "annex": "bijlage M.3"},
}


def nbn_text(text: str, standard: str = "1") -> str:
    """A text with the fields of the project's Belgian standard filled in."""
    return text.format(**NBN[standard])


# The standards that were followed: the test report shall name them (ISO 16283-1/-2 clause 14,
# ISO 717 5.1 / 4.4, ISO 10052 clause 8), state that the result comes from a field measurement
# (engineering or survey method) and from one-third-octave band values (ISO 717-1 5.3, 717-2 4.4).
METHOD = {
    "airborne": "luchtgeluid: veldmeting volgens ISO 16283-1:2014 (ingenieursmethode), "
                "beoordeling volgens ISO 717-1:2020, berekend uit tertsbandwaarden",
    "impact": "contactgeluid: veldmeting met de hamerklopmachine volgens ISO 16283-2:2020 "
              "(ingenieursmethode), beoordeling volgens ISO 717-2:2020, berekend uit "
              "tertsbandwaarden",
    "installation": "installatiegeluid: veldmeting volgens ISO 10052:2021 (controlemethode), "
                    "beoordeling volgens {nbn}",
    # ISO 16283-3 is not available to us: the method is described, the standard is not claimed
    "facade": "gevelgeluidisolatie: veldmeting met een luidspreker als geluidbron (globale "
              "methode, buitengeluiddrukniveau 2 m voor de gevel), beoordeling volgens "
              "ISO 717-1:2020, berekend uit tertsbandwaarden",
}
# a façade without measured reverberation time: a deviation, always stated with the method
METHOD_FACADE_T0 = "; nagalmtijd niet gemeten, T = T0 = 0,5 s aangenomen (zie toelichting)"
# installation noise with the integrated method: the deviation is stated with the standard ...
METHOD_INSTALLATION_DEVIATION = "; afwijking: ge\u00efntegreerde methode (zie toelichting)"
# ... or, when that remark is switched off, the standard is not claimed as the measurement method
METHOD_INSTALLATION_FORMULAS = ("installatiegeluid: berekend met de formules van ISO 10052:2021, "
                                "beoordeling volgens {nbn}")
LIMIT_PREFIX = {"airborne": "\u2265", "impact": "\u2264",   # limit value: DnT >= ..., L'nT <= ...
                "facade": "\u2265"}
DETAIL_EVALUATION = {
    "airborne": "Veldmeting ISO 16283-1:2014 (ingenieursmethode), beoordeling ISO 717-1:2020 "
                "uit tertsbandwaarden.",
    "impact": "Veldmeting ISO 16283-2:2020 (ingenieursmethode, hamerklopmachine), beoordeling "
              "ISO 717-2:2020 uit tertsbandwaarden.",
    "facade": "Veldmeting met een luidspreker als geluidbron (globale methode), beoordeling "
              "ISO 717-1:2020 uit tertsbandwaarden.",
}
# measurement uncertainty, ISO 12999-1:2020 (calc/iso12999.py): situation B, k = 1
DETAIL_UNCERTAINTY = "{quantity} = {value} \u00b1 {u} dB (k = 1; ISO 12999-1:2020, situatie B)."
NOTE_UNCERTAINTY = (
    "De meetonzekerheid U is de uitgebreide meetonzekerheid van de getoetste waarde volgens "
    "ISO 12999-1:2020, situatie B (metingen in hetzelfde gebouw door verschillende meetploegen, "
    "tabel 3 en 5), met dekkingsfactor k = 1 (betrouwbaarheid 68 % tweezijdig, 84 % eenzijdig). "
    "Deze waarden gelden niet voor ontvangstruimten kleiner dan 25 m\u00b3. Voor "
    "installatiegeluid geeft ISO 12999-1 geen meetonzekerheid.")
NOTE_UNCERTAINTY_CHECK = ("De toetsing aan de eis gebeurt op de gemeten waarde, zonder de "
                          "meetonzekerheid te verrekenen.")
NOTE_UNCERTAINTY_CHECK_NBN = ("De toetsing aan de eis gebeurt op de gemeten waarde met de "
                              "tolerantie van {nbn_short}; de meetonzekerheid wordt daarbij "
                              "niet apart verrekend.")
# in-situ tolerance, NBN S 01-400-1:2022 5.4, 6.4, 8.4 / NBN S 01-400-3:2026 5.2, 6.2, 8.4
NOTE_TOLERANCE = (
    "Toetsing volgens {nbn} ({clauses}): een in situ gemeten resultaat, "
    "afgerond op 1 dB, voldoet ook als het hoogstens 2 dB slechter is dan de eis "
    "(installatiegeluid: 1 dB). Voor ontvangstruimten kleiner dan 25 m\u00b3, uitgezonderd "
    "slaapkamers, is dat 4 dB (installatiegeluid: 3 dB). Zulke resultaten zijn aangeduid als "
    "'voldoet binnen tolerantie'.")
# façade, NBN S 01-400-1:2022 Annex F.3 (NBN S 01-400-3:2026 Annex M.3 has the same numbers)
NOTE_TOLERANCE_FACADE = (
    "Voor gevelgeluidisolatie is de tolerantie 3 dB, en 5 dB voor ontvangstruimten kleiner dan "
    "25 m\u00b3, uitgezonderd slaapkamers ({nbn}, {annex}).")
DETAIL_TOLERANCE = "tolerantie {tol} dB"
DETAIL_TOLERANCE_SMALL = " (ruimte < 25 m\u00b3)"
FACT_BASIS = "Eisen getoetst aan"
REMARKS = "Opmerkingen"
SECTION_AIRBORNE, SECTION_IMPACT = "Luchtgeluidisolatie", "Contactgeluiddrukniveau"
SECTION_INSTALLATION = "Installatiegeluid"
SECTION_FACADE = "Gevelgeluidisolatie"
SECTION_COMPARISON = "Vergelijking"
SECTION_EQUIPMENT = "Apparatuur"
SECTION_NOTES = "Toelichting"
SECTION_ROOMS = "Ruimten"
ROOMS_INTRO = "Foto's van de ruimten waarop de metingen betrekking hebben."

KIND_WORD = {"airborne": "luchtgeluid", "impact": "contactgeluid",
             "installation": "installatiegeluid", "facade": "gevelgeluid"}
KIND_TITLE = {"airborne": "Luchtgeluidisolatie", "impact": "Contactgeluiddrukniveau",
              "installation": "Installatiegeluid", "facade": "Gevelgeluidisolatie"}
KIND_AXIS = {"airborne": "hoger is beter", "impact": "lager is beter",
             "installation": "lager is beter", "facade": "hoger is beter"}
CURVES_HEAD = {"airborne": "Luchtgeluid: DnT per band", "impact": "Contactgeluid: L'nT per band",
               "facade": "Gevelgeluid: D2m,nT per band"}
CURVES_TITLE = {"airborne": "Gestandaardiseerd geluidsniveauverschil DnT",
                "impact": "Gestandaardiseerd contactgeluidsdrukniveau L'nT",
                "facade": "Gestandaardiseerd geluidsniveauverschil van de gevel D2m,nT"}
BAND_TABLE_CAPTION = "{name} per tertsband [dB]"
# added only when a band of the table is a limit value
BAND_TABLE_LIMITS = ("; banden dicht bij het achtergrondgeluiddrukniveau zijn gearceerd: dat zijn "
                     "grenswaarden ({name} {sign} de getoonde waarde)")
COL_MEASUREMENT = "Meting"
COL_MEASUREMENT_IMPACT = "Meting (bronruimte \u2192 ontvangstruimte)"
COL_MEASUREMENT_FACADE = "Meting (gevel \u2192 ontvangstruimte)"
COL_REQUIREMENT = "Eis ({basis})"
COL_REQUIREMENT_PLAIN = "Eis"
COL_VALUE = "Waarde [dB]"
COL_QUANTITY = "Grootheid"
COL_CHECK = "Toetsing"
COL_REMARKS = "Opmerkingen"

CHECK_TEXT = {"none": "", "no_result": "geen resultaat", "complies": "Voldoet",
              "tolerance": "Voldoet binnen tolerantie",
              "fails": "Voldoet niet", "inconclusive": "Niet conclusief"}
RT_TEXT = {"t30": "T30 (RT30)", "t20": "T20 (RT20)", "edt": "EDT",
           "assumed": "niet gemeten, T0 = 0,5 s aangenomen"}
RT_FACADE_ASSUMED = "gevelgeluid: niet gemeten, T = T0 = 0,5 s aangenomen (afwijking)"

ROLE_TEXT = {"source": "Geluiddrukniveaus bronruimte", "receiver": "Geluiddrukniveaus ontvangstruimte",
             "tapping": "Contactgeluiddrukniveaus ontvangstruimte", "background": "Achtergrondgeluiddrukniveau",
             "rt": "Nagalmtijd", "level": "Geluiddrukniveaus installatiegeluid",
             "outdoor": "Buitengeluiddrukniveaus 2 m voor de gevel"}
ROOM_LABEL = {"source": "Bronruimte", "tapping": "Bronruimte",
              "receiver": "Ontvangstruimte", "facade": "Gevel"}

# installation noise (ISO 10052 as used by NBN S 01-400-1)
RT_INSTALLATION = "T30, T20 waar T30 ontbreekt (installatiegeluid)"
RT_T20_FALLBACK = ", T20 waar T30 ontbreekt"
# a reverberation time taken from another room is a deviation: always on the first page
RT_BORROWED = "niet in de ruimte zelf gemeten, overgenomen van een andere ruimte: {items}"
RT_BORROWED_ITEM = "{room} (van {source})"
METHOD_TEXT = {"integrated": "Ge\u00efntegreerde methode: microfoon tijdens de meting door de "
                             "ruimte bewogen",
               "positions": "E\u00e9n meting nabij de hoek en twee metingen in het galmveld"}
INSTALL_LEVEL = {"laeq": "LAeq", "lafmax": "LAFmax"}
INSTALL_HEAD = ["Meetbestand", "Tijdvenster [s]", "Duur [s]", "{level}\n[dB]",
                "Boven achtergrond\n[dB]"]
INSTALL_WHOLE = "volledig ({end})"
INSTALL_RT_HEAD = ["Octaafband [Hz]", "Tertsbanden [Hz]", "T per tertsband [s]", "T octaaf [s]"]
DETAIL_INSTALL = ("Gemeten {level} = {measured} dB (energetisch gemiddelde van de metingen); "
                  "nagalmindex k = {k} dB; {quantity} = {measured} \u2212 {k} = {lnt} dB, "
                  "afgerond op 1 dB.")
DETAIL_INSTALL_BG = "Achtergrondgeluiddrukniveau LAeq = {bg} dB (alleen gecontroleerd, niet afgetrokken)."
DETAIL_INSTALL_RT = ("k = 10 lg((T500 + T1000 + T2000) / (3 \u00d7 0,5 s)); T per octaaf is het "
                     "rekenkundig gemiddelde van de drie tertsbanden (T30, of T20 waar T30 "
                     "ontbreekt).")
DETAIL_INSTALL_OVER = ("Minder dan 6 dB boven het achtergrondgeluiddrukniveau: de waarde is "
                      "overschat (ISO 10052, 6.2.1).")
DETAIL_INSTALL_NO_BG = ("Achtergrondgeluiddrukniveau niet gemeten: niet gecontroleerd of de "
                        "waarde overschat is.")
# bands close to the background (limit values, ISO 16283-1/-2 clause 14): {effect} names the
# results the note is about, see limit_effect()
NOTE_LIMIT_INCONCLUSIVE = (
    "Niet conclusief: een of meer tertsbanden liggen dicht bij het achtergrondgeluiddrukniveau "
    "(6 dB of minder erboven). Zo'n band wordt gecorrigeerd met een vaste 1,3 dB en is slechts "
    "een grenswaarde, waardoor {effect} kan uitvallen. Of aan de eis voldaan is, kan niet met "
    "zekerheid worden vastgesteld.")
NOTE_LIMIT_NO_EFFECT = (
    "Banden die dicht bij het achtergrondgeluiddrukniveau liggen (6 dB of minder erboven) worden "
    "gecorrigeerd met een vaste 1,3 dB en zijn slechts grenswaarden; ze hebben het resultaat van "
    "de metingen waarin ze voorkomen niet be\u00efnvloed.")
NOTE_LIMIT_NEUTRAL = (
    "Banden die dicht bij het achtergrondgeluiddrukniveau liggen (6 dB of minder erboven) worden "
    "gecorrigeerd met een vaste 1,3 dB en zijn slechts grenswaarden (gearceerd in de tabellen). "
    "Ze kunnen {effect} doen uitvallen.")
# remarks per measurement switched off: the notes name what the standards require
FALLBACK_LIMIT = ("Metingen met tertsbanden die slechts een grenswaarde zijn (6 dB of minder boven "
                  "het achtergrondgeluiddrukniveau): {names}.")
FALLBACK_OVER = ("Installatiegeluid minder dan 6 dB boven het achtergrondgeluiddrukniveau, waarde "
                 "overschat: {names}.")
FALLBACK_NO_BG = "Installatiegeluid zonder controle van het achtergrondgeluiddrukniveau: {names}."
FALLBACK_ERROR = "Zonder resultaat: {items}."
HISTORY_TITLE = "{file}: niveauverloop, het gebruikte tijdvenster is gearceerd"
NOTE_INSTALLATION = (
    "LAeq,nT en LAFmax,nT zijn het gestandaardiseerde equivalente en maximale installatiegeluid "
    "(lager is beter): het A-gewogen geluiddrukniveau, energetisch gemiddeld over de metingen, "
    "verminderd met de nagalmindex k = 10 lg((T500 + T1000 + T2000) / (3 \u00d7 0,5 s)), "
    "afgerond op 1 dB (formules van ISO 10052, zoals gebruikt in {nbn_short}). LAFmax is "
    "het hoogste niveau met tijdweging Fast binnen het tijdvenster. Er wordt geen correctie "
    "voor het achtergrondgeluiddrukniveau toegepast; ligt het niveau minder dan 6 dB erboven, "
    "dan is de waarde overschat.")
NOTE_INTEGRATED = (
    "Ge\u00efntegreerde methode: in plaats van \u00e9\u00e9n meting nabij de hoek en twee "
    "metingen in het galmveld (ISO 10052, 6.3.4) is de microfoon tijdens de meting door de "
    "ruimte bewogen.")
NOTE_FACADE = (
    "D2m,nT,w is de gewogen gestandaardiseerde gevelgeluidisolatie (hoger is beter): het verschil "
    "tussen het buitengeluiddrukniveau op 2 m voor de gevel (L1,2m) en het geluiddrukniveau in de "
    "ontvangstruimte (L2), gestandaardiseerd naar een nagalmtijd van 0,5 s. D_Atr = D2m,nT,w + Ctr "
    "is de grootheid van de eis voor gevels in {nbn_short}. De beoordeling gebeurt op basis van "
    "de tertsbandniveaus van 100 tot 3150 Hz volgens ISO 717-1.")
# only when a façade is checked against D2m,A
NOTE_FACADE_GALLERY = " D2m,A = D2m,nT,w + C is de grootheid voor gevels aan een gemeenschappelijke gang."
NOTE_FACADE_METHOD = (
    "Werkwijze gevelgeluidisolatie: een luidspreker buiten straalt geluid naar de gevel; L1,2m "
    "is gemeten door met de microfoon op 2 m afstand langs de gevel te lopen, L2 in de "
    "ontvangstruimte. L1,2m en L2 zijn na elkaar gemeten. Het geluiddrukniveau in de "
    "ontvangstruimte is gecorrigeerd voor het achtergrondgeluiddrukniveau zoals bij "
    "luchtgeluid (ISO 16283-1, 9.2).")
NOTE_FACADE_T0 = (
    "Afwijking: de nagalmtijd van de ontvangstruimte is niet gemeten. Er is T = T0 = 0,5 s "
    "aangenomen, zodat de correctie 10 lg(T/T0) nul is; de getoonde D2m,nT,w is daardoor in "
    "feite het niet-gestandaardiseerde geluidsniveauverschil D2m,w.")
NOTE_FACADE_REQUIREMENT = ("Gevelgeluidisolatieresultaten moeten minstens gelijk zijn aan de "
                           "eis; per meting staat bij de eis welke grootheid getoetst is.")
NOTE_MARGIN = " De marge is het verschil in dB (positief = beter dan de eis)."
NOTE_UNCERTAINTY_FACADE = " Voor gevelgeluidisolatie wordt geen meetonzekerheid vermeld."
NOTE_INSTALL_REQUIREMENT = ("Installatiegeluidresultaten moeten hoogstens gelijk zijn aan de "
                            "eis. De marge is het verschil in dB (positief = beter dan de eis).")
NOTE_INSTALL_INCONCLUSIVE = (
    "Niet conclusief (installatiegeluid): het geluiddrukniveau lag minder dan 6 dB boven het "
    "achtergrondgeluiddrukniveau. Het resultaat is daardoor mogelijk te hoog; of aan de eis "
    "voldaan is, kan niet met zekerheid worden vastgesteld. Blijft het niveau ook na aftrek van "
    "het achtergrondgeluiddrukniveau boven de eis, dan luidt het besluit wel 'Voldoet niet'.")
ROOM_ROLE = {"receiver": "ontvangstruimte", "source": "bronruimte", "tapping": "bronruimte"}

EQUIP_HEAD = ("Instrument", "Serienummer", "Gebruikt voor")
FILES_TITLE = "Meetbestanden"
FILES_TITLE_DATES = "Meetbestanden (datum en tijd van de meting)"
PHOTO_UNREADABLE = "Foto kon niet worden gelezen: {name}"

# detail page
DETAIL_NO_RATING = "Beoordeling niet mogelijk (geen nagalmtijd bij {missing} Hz)"
DETAIL_SHIFT = ("Referentiecurve verschoven {shift} dB; som van de ongunstige afwijkingen "
                "{sum} dB (maximum 32,0 dB); T = {t}.")
DETAIL_REQUIREMENT = "Eis {basis} {requirement}"
DETAIL_T_ASSUMED = "T0 = 0,5 s (aangenomen, niet gemeten)"
DETAIL_FACADE_ASSESSED = "{short} = {basis} = {value} dB"
DETAIL_CORRECTION = ("Correctie = correctie voor het achtergrondgeluiddrukniveau, toegepast op het geluiddrukniveau "
                     "in de ontvangstruimte.")
DETAIL_LIMIT = ("* 6 dB of minder boven het achtergrondgeluiddrukniveau: vaste correctie van "
                "1,3 dB, de waarde is slechts een grenswaarde ({quantity} {sign} \u2026, "
                "gearceerd).")
AIRBORNE_HEAD = ["Band\n[Hz]", "L1\n[dB]", "L2\ngemeten", "Lb\n[dB]", "L2\ngecorr.",
                 "Correc-\ntie [dB]", "T [s]", "D\n[dB]", "DnT\n[dB]", "Ref.-\ncurve",
                 "Ongunst.\nafw."]
FACADE_HEAD = ["Band\n[Hz]", "L1,2m\n[dB]", "L2\ngemeten", "Lb\n[dB]", "L2\ngecorr.",
               "Correc-\ntie [dB]", "T [s]", "D2m\n[dB]", "D2m,nT\n[dB]", "Ref.-\ncurve",
               "Ongunst.\nafw."]
IMPACT_HEAD = ["Band\n[Hz]", "Li\ngemeten", "Lb\n[dB]", "Li\ngecorr.", "Correc-\ntie [dB]",
               "T [s]", "L'nT\n[dB]", "Ref.-\ncurve", "Ongunst.\nafw."]


def install_window(start: int, end, duration: int) -> str:
    """'5-35' or 'volledig (0-10)': the time window of one installation noise file in seconds."""
    if start == 0 and end is None:
        return INSTALL_WHOLE.format(end=f"0-{duration}")
    return f"{start}-{duration if end is None else end}"


def summary_counts(n_air: int, n_imp: int) -> str:
    parts = ([f"{n_air} luchtgeluid"] if n_air else []) + ([f"{n_imp} contactgeluid"]
                                                           if n_imp else [])
    return f"{n_air + n_imp} {'meting' if n_air + n_imp == 1 else 'metingen'} ({', '.join(parts)})."


def limit_effect(kinds) -> str:
    """What limit-value bands can do to the results of these kinds of measurement:
    sound insulation (airborne, façade) can only be too low, impact sound only too high.
    {'airborne', 'facade', 'impact'} -> 'het luchtgeluid- of gevelgeluidresultaat te laag of
    het contactgeluidresultaat te hoog'."""
    low = [w for k, w in (("airborne", "luchtgeluid"), ("facade", "gevelgeluid")) if k in kinds]
    parts = []
    if low:                                   # 'luchtgeluid- of gevelgeluidresultaat'
        parts.append("het " + "- of ".join(low) + "resultaat te laag")
    if "impact" in kinds:
        parts.append("het contactgeluidresultaat te hoog")
    if not parts:                             # not expected: the general wording
        return "het luchtgeluidresultaat te laag of het contactgeluidresultaat te hoog"
    return " of ".join(parts)


def count_metingen(n: int) -> str:
    return f"{n} {'meting' if n == 1 else 'metingen'}"


# ----------------------------------------------------------------------------- measurement names
_SUFFIX = re.compile(r" (#\d+)$")


def display_name(ev) -> str:
    """'luchtgeluid A naar B (muur)': the automatic name of a measurement in Dutch.

    Built from the parts (not by replacing words in the English name), so a room or comment
    that happens to contain ' to ' is left alone."""
    if ev.source_room:
        core = f"{KIND_WORD[ev.kind]} {ev.source_room} naar {ev.receiver_room}"
    else:                              # installation noise without source room: '... in <room>'
        core = f"{KIND_WORD[ev.kind]} {'in' if ev.kind == 'installation' else 'naar'} " \
               f"{ev.receiver_room}"
    if ev.comment.strip():
        core += f" ({ev.comment.strip()})"
    m = _SUFFIX.search(ev.name)
    return f"{core} {m.group(1)}" if m else core


# ----------------------------------------------------------------------------- notes and errors
# calc/building.py writes its per-measurement notes and errors in English (they also feed the
# viewer and the JSON). For the Dutch report they are translated here; a text that is not
# recognised is shown unchanged rather than dropped.
_NOTE_PATTERNS = [
    (re.compile(r"^no rating: reverberation time missing at (.*) Hz$"),
     r"geen beoordeling: nagalmtijd ontbreekt bij \1 Hz"),
    (re.compile(r"^(\d+) band\(s\) within 6 dB of background \(lower limit\)$"),
     r"\1 band(en) binnen 6 dB van het achtergrondgeluiddrukniveau (ondergrens)"),
    (re.compile(r"^(\d+) band\(s\) within 6 dB of background \(upper limit\)$"),
     r"\1 band(en) binnen 6 dB van het achtergrondgeluiddrukniveau (bovengrens)"),
    (re.compile(r"^averaged over several files$"), "gemiddeld over meerdere bestanden"),
    (re.compile(r"^file not found: (.*)$"), r"bestand niet gevonden: \1"),
    (re.compile(r"^receiving room '(.*)' does not exist$"), r"ontvangstruimte '\1' bestaat niet"),
    (re.compile(r"^source room '(.*)' does not exist$"), r"bronruimte '\1' bestaat niet"),
    (re.compile(r"^no source room level files$"), "geen bestanden met geluiddrukniveaus van de bronruimte"),
    (re.compile(r"^no receiving room level files$"),
     "geen bestanden met geluiddrukniveaus van de ontvangstruimte"),
    (re.compile(r"^no tapping machine level files$"),
     "geen bestanden met contactgeluiddrukniveaus van de ontvangstruimte"),
    (re.compile(r"^no reverberation time files for room '(.*)'$"),
     r"geen nagalmtijdbestanden voor ruimte '\1'"),
    (re.compile(r"^no background files \(building or room\)$"),
     "geen bestanden met het achtergrondgeluiddrukniveau (gebouw of ruimte)"),
    # installation noise
    (re.compile(r"^integrated method \(moving microphone\)$"),
     "ge\u00efntegreerde methode (bewegende microfoon)"),
    (re.compile(r"^T20 used at (.*) Hz \(no T30\)$"), r"T20 gebruikt bij \1 Hz (geen T30)"),
    (re.compile(r"^background not checked$"), "achtergrondgeluiddrukniveau niet gecontroleerd"),
    (re.compile(r"^(.*): seconds (.*) marked by the instrument, left out$"),
     r"\1: seconden \2 door het meettoestel gemarkeerd, niet gebruikt"),
    (re.compile(r"^within 6 dB of background \(value overestimated\)$"),
     "minder dan 6 dB boven het achtergrondgeluiddrukniveau (waarde overschat)"),
    (re.compile(r"^does not comply even with the background subtracted \(at least (\d+) dB\)$"),
     r"voldoet ook na aftrek van het achtergrondgeluid niet (minstens \1 dB)"),
    (re.compile(r"^(.*): only (.*) used$"), r"\1: enkel \2 gebruikt"),
    (re.compile(r"^reverberation time not measured in this room; taken from: (.*)$"),
     r"nagalmtijd niet in deze ruimte gemeten; overgenomen van: \1"),
    (re.compile(r"^room '(.*)' does not exist$"), r"ruimte '\1' bestaat niet"),
    (re.compile(r"^no installation noise level files$"),
     "geen bestanden met geluiddrukniveaus van het installatiegeluid"),
    # façade
    (re.compile(r"^reverberation time not measured: T = T0 = 0.5 s assumed \(result is D2m\)$"),
     "nagalmtijd niet gemeten: T = T0 = 0,5 s aangenomen (resultaat is D2m)"),
    (re.compile(r"^no outdoor level files \(L1,2m\)$"),
     "geen bestanden met buitengeluiddrukniveaus (L1,2m)"),
]


def note_text(note: str) -> str:
    for pattern, replacement in _NOTE_PATTERNS:
        if pattern.match(note):
            return pattern.sub(replacement, note)
    return note
