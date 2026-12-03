"""House style of the PDF report: the local brand folder (name, logos, fonts), the .otf -> .ttf
conversion, and the report drawn with a brand. No real brand files are used: the logo is
drawn here, the fonts are DejaVu (from matplotlib) or a tiny CFF font built here."""
import json
from pathlib import Path

import pytest

from export.brand import STYLES, Brand, convert_folder, drop_ligatures, load_brand, otf_to_ttf

pytest.importorskip("reportlab")
pypdf = pytest.importorskip("pypdf")


def dejavu() -> dict:
    import matplotlib
    folder = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    files = ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf",
             "DejaVuSans-BoldOblique.ttf")
    return {s: folder / f for s, f in zip(STYLES, files)}


def logo(path: Path) -> Path:
    from PIL import Image
    Image.new("RGBA", (200, 126), (255, 255, 255, 255)).save(path)
    return path


def cff_font(path: Path, family="Tiny", style="Regular") -> Path:
    """An OpenType font with CFF outlines (like TT Norms): .notdef, space, 'a' and an 'st'
    ligature in GSUB 'liga'."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    fb = FontBuilder(1000, isTTF=False)
    names = [".notdef", "space", "a", "s", "t", "s_t"]
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({32: "space", 97: "a", 115: "s", 116: "t"})
    strings = {}
    for n in names:
        pen = T2CharStringPen(500, None)
        if n != "space":                                  # a box with a curve: cubic -> quadratic
            pen.moveTo((50, 0))
            pen.lineTo((450, 0))
            pen.curveTo((450, 300), (300, 700), (50, 700))
            pen.closePath()
        strings[n] = pen.getCharString()
    fb.setupCFF(family + "-" + style, {"FullName": f"{family} {style}"}, strings, {})
    fb.setupHorizontalMetrics({n: (500, 50) for n in names})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": family, "styleName": style})
    fb.setupOS2()
    fb.setupPost()
    addOpenTypeFeaturesFromString(fb.font, "feature liga { sub s t by s_t; } liga;")
    fb.save(str(path))
    return path


# ----------------------------------------------------------------------------- the folder
def test_no_folder_or_no_file_is_an_empty_brand(tmp_path, monkeypatch):
    assert load_brand(tmp_path / "missing") == Brand()
    monkeypatch.setenv("REPORT_BRAND_DIR", str(tmp_path))
    assert load_brand() == Brand() and not Brand().has_fonts
    (tmp_path / "brand.json").write_text("{not json", encoding="utf-8")
    assert load_brand() == Brand()


def test_paths_relative_to_the_folder_and_missing_files_ignored(tmp_path):
    logo(tmp_path / "white.png")
    fonts = {s: str(p) for s, p in dejavu().items()}              # absolute paths work too
    fonts["italic"] = "fonts/gone.ttf"
    (tmp_path / "brand.json").write_text(json.dumps(
        {"name": "Testbureau", "logo_on_dark": "white.png", "logo_on_light": "dark.png",
         "fonts": fonts}), encoding="utf-8")
    b = load_brand(tmp_path)
    assert b.name == "Testbureau" and b.logo_on_dark == tmp_path / "white.png"
    assert b.logo_on_light is None                               # not there: no logo
    assert "italic" not in b.fonts and not b.has_fonts           # all four styles are needed


# ----------------------------------------------------------------------------- conversion
def test_otf_to_ttf_gives_a_font_reportlab_can_embed(tmp_path):
    from fontTools.ttLib import TTFont as F
    from reportlab.pdfbase.ttfonts import TTFont
    src = cff_font(tmp_path / "Tiny-Regular.otf")
    with pytest.raises(Exception):                               # why the conversion exists
        TTFont("TinyOtf", str(src))
    out = otf_to_ttf(src, tmp_path / "Tiny-Regular.ttf")
    font = F(str(out))
    assert "glyf" in font and "CFF " not in font and font.sfntVersion == "\x00\x01\x00\x00"
    assert font["glyf"]["a"].numberOfContours == 1               # the outline survived
    assert font.getBestCmap()[97] == "a"
    TTFont("TinyTtf", str(out))                                  # reportlab accepts it
    liga = [r for r in font["GSUB"].table.FeatureList.FeatureRecord if r.FeatureTag == "liga"]
    assert liga and all(not r.Feature.LookupListIndex for r in liga)   # no s_t join


def test_drop_ligatures_removes_apple_substitutions():
    from fontTools.ttLib import TTFont, newTable
    font = TTFont()
    font["feat"] = newTable("feat")
    drop_ligatures(font)                                         # morx/feat: TT Norms has them
    assert "feat" not in font


def test_convert_folder_writes_the_fonts_and_keeps_brand_json(tmp_path):
    src = tmp_path / "otf"
    src.mkdir()
    for style in ("Regular", "Bold", "Italic", "BoldItalic"):
        cff_font(src / f"Tiny-{style}.otf", style=style)
    brand = tmp_path / "brand"
    brand.mkdir()
    (brand / "brand.json").write_text('{"name": "Testbureau"}', encoding="utf-8")
    found = convert_folder(src, brand)
    assert set(found) == set(STYLES)
    b = load_brand(brand)
    assert b.name == "Testbureau" and b.has_fonts
    assert b.fonts["bold_italic"] == brand / "fonts" / "Tiny-BoldItalic.ttf"


# ----------------------------------------------------------------------------- the report
def _report(tmp_path, brand, name="Woning Peeters"):
    from calc.building import Project
    from export.pdf_report import ReportOptions, build_pdf_report
    out = build_pdf_report(Project(name=name), [], tmp_path / "r.pdf",
                           ReportOptions(per_measurement_pages=False), brand=brand)
    reader = pypdf.PdfReader(str(out))
    fonts = {str(f.get_object()["/BaseFont"]).split("+")[-1]
             for p in reader.pages for f in p["/Resources"].get("/Font", {}).values()}
    return " ".join(reader.pages[0].extract_text().split()), fonts


def test_report_without_brand_uses_dejavu_and_has_no_company(tmp_path):
    text, fonts = _report(tmp_path, Brand())
    assert text.startswith("Geluidsmetingen Woning Peeters")     # title band first
    assert "DejaVuSans" in fonts and "Pagina 1 van 1" in text


def test_report_with_brand(tmp_path):
    from export import pdf_report
    brand = Brand(name="Testbureau", logo_on_dark=logo(tmp_path / "w.png"), fonts=dejavu())
    text, _ = _report(tmp_path, brand, name="Huis → tuin")
    assert text.startswith("Geluidsmetingen Huis → tuin")
    assert "Testbureau Pagina 1 van 1" in text                  # footer strip
    assert pdf_report.FONT.startswith("Brand")
    _report(tmp_path, Brand())                                   # the next report: no brand
    assert pdf_report.FONT == "DejaVu"


def test_missing_characters_fall_back_to_dejavu(tmp_path):
    from export import pdf_report
    src = cff_font(tmp_path / "Tiny-Regular.otf")
    tiny = otf_to_ttf(src, tmp_path / "Tiny.ttf")
    pdf_report._register_fonts(Brand(fonts={s: tiny for s in STYLES}))
    try:
        assert pdf_report.with_fallback("a → b") == 'a <font name="DejaVu">→</font> b'
        assert pdf_report.with_fallback("<b>plain</b>") == "<b>plain</b>"
        assert pdf_report.font_for("aaa").startswith("Brand")
        assert pdf_report.font_for("a→") == "DejaVu"
    finally:
        pdf_report._register_fonts(Brand())
    assert pdf_report.with_fallback("a → b") == "a → b"          # DejaVu has everything
