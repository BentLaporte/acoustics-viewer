"""The house style of the PDF report: company name, logos and fonts, read from a local folder.

The colours are fixed in `pdf_report.py`. The name, the logos and the fonts are NOT in this
repository: they belong to the company, and the font licence does not allow sharing the files.
They live in a brand folder on the computer that makes the reports:

    <brand folder>/brand.json      {"name": "SonIQ",
                                    "logo_on_dark": "logo-wit.png",
                                    "logo_on_light": "logo-zwart.png",
                                    "fonts": {"regular": "fonts/X-Regular.ttf", "bold": ...,
                                              "italic": ..., "bold_italic": ...}}

Paths in brand.json are relative to the folder (absolute paths work too). Every key is
optional: without a logo the report has no logo, without fonts it uses DejaVu.

Where the folder is: the environment variable REPORT_BRAND_DIR, else ~/.acoustics-viewer/brand.

reportlab only embeds TrueType fonts (.ttf, quadratic outlines). Many fonts come as .otf with
PostScript (CFF, cubic) outlines; `python -m export.brand convert SRC_DIR BRAND_DIR` converts
them once (curves to quadratic, within 1 font unit) and writes a brand.json for the fonts.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

ENV = "REPORT_BRAND_DIR"
STYLES = ("regular", "bold", "italic", "bold_italic")


def brand_dir() -> Path:
    """The brand folder: REPORT_BRAND_DIR, else ~/.acoustics-viewer/brand (may not exist)."""
    env = os.environ.get(ENV)
    return Path(env) if env else Path.home() / ".acoustics-viewer" / "brand"


@dataclass
class Brand:
    name: str = ""                                 # in the footer of every page
    logo_on_dark: Path | None = None               # the header band of the first page
    logo_on_light: Path | None = None              # the top of the other pages
    fonts: dict[str, Path] = field(default_factory=dict)   # STYLES -> .ttf

    @property
    def has_fonts(self) -> bool:
        """All four styles are there: reportlab needs them for <b> and <i> in paragraphs."""
        return all(s in self.fonts for s in STYLES)


def load_brand(folder: Path | str | None = None) -> Brand:
    """The brand of the folder (default brand_dir()); an empty Brand when there is none.

    A file named in brand.json that does not exist is ignored (the report then looks as
    without it), so a moved logo never stops a report."""
    folder = Path(folder) if folder else brand_dir()
    path = folder / "brand.json"
    if not path.is_file():
        return Brand()
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Brand()

    def file(value) -> Path | None:
        if not isinstance(value, str) or not value:
            return None
        p = Path(value)
        p = p if p.is_absolute() else folder / p
        return p if p.is_file() else None

    fonts = {s: file((d.get("fonts") or {}).get(s)) for s in STYLES}
    return Brand(name=str(d.get("name") or ""), logo_on_dark=file(d.get("logo_on_dark")),
                 logo_on_light=file(d.get("logo_on_light")),
                 fonts={s: p for s, p in fonts.items() if p})


# ----------------------------------------------------------------------------- .otf -> .ttf
def otf_to_ttf(src: Path | str, dst: Path | str, max_err: float = 1.0) -> Path:
    """Convert an OpenType font with CFF outlines to TrueType outlines (glyf).

    CFF glyphs are cubic Bezier curves, TrueType glyphs quadratic ones: cu2qu splits every
    cubic into quadratics that stay within max_err font units (of 1000 per em: invisible).
    The tables that describe CFF are replaced by their TrueType counterparts. This is the
    recipe of the fontTools 'otf2ttf' snippet."""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont, newTable

    font = TTFont(str(src))
    if "glyf" in font:                             # already TrueType: just copy
        font.save(str(dst))
        return Path(dst)
    if font.sfntVersion != "OTTO" or "CFF " not in font:
        raise ValueError(f"{Path(src).name}: not an OpenType CFF font")
    order = font.getGlyphOrder()
    glyph_set = font.getGlyphSet()
    glyphs = {}
    for name in glyph_set.keys():
        pen = TTGlyphPen(glyph_set)
        # CFF contours run counter-clockwise, TrueType clockwise: reverse them
        glyph_set[name].draw(Cu2QuPen(pen, max_err, reverse_direction=True))
        glyphs[name] = pen.glyph()
    font["loca"] = newTable("loca")
    font["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = glyphs
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    glyf.compile(font)
    hmtx = font["hmtx"]                            # left side bearing = the new xMin
    for name, glyph in glyf.glyphs.items():
        if hasattr(glyph, "xMin"):
            hmtx[name] = (hmtx[name][0], glyph.xMin)
    font["maxp"] = maxp = newTable("maxp")         # version 1.0: the TrueType one
    maxp.tableVersion = 0x00010000
    for key in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs",
                "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions",
                "maxComponentElements"):
        setattr(maxp, key, 0)
    maxp.maxZones = 1
    maxp.compile(font)
    post = font["post"]
    post.formatType, post.extraNames, post.mapping, post.glyphOrder = 2.0, [], {}, order
    font.sfntVersion = "\000\001\000\000"
    drop_ligatures(font)
    font.save(str(dst))
    return Path(dst)


LIGATURES = ("liga", "dlig", "clig")


def drop_ligatures(font) -> None:
    """Switch off the ligatures of a font (fontTools TTFont), in place.

    Text shapers (matplotlib 3.11 through HarfBuzz, browsers) apply ligatures by default, and
    some fonts have decorative st / ct joins among them: 'Gestandaardiseerd' then gets a curl
    between s and t. TT Norms keeps its substitutions in Apple's 'morx' table (described by
    'feat'), which HarfBuzz applies when there is no OpenType GSUB: those tables are removed.
    In a GSUB the ligature features stay (their indices are used elsewhere in the table) but
    lose their lookups, so they do nothing. Kerning is not touched."""
    for tag in ("morx", "mort", "feat"):
        if tag in font:
            del font[tag]
    if "GSUB" not in font or not font["GSUB"].table.FeatureList:
        return
    for record in font["GSUB"].table.FeatureList.FeatureRecord:
        if record.FeatureTag in LIGATURES:
            record.Feature.LookupListIndex = []
            record.Feature.LookupCount = 0


# which .otf is which style: the usual file name endings
_ENDINGS = {"regular": "-Regular", "bold": "-Bold", "italic": "-Italic",
            "bold_italic": "-BoldItalic"}


def convert_folder(src: Path | str, brand: Path | str) -> dict[str, Path]:
    """Convert the four styles in src (files ending in -Regular, -Bold, -Italic, -BoldItalic)
    to <brand>/fonts/*.ttf and record them in <brand>/brand.json (other keys are kept)."""
    src, brand = Path(src), Path(brand)
    out = brand / "fonts"
    out.mkdir(parents=True, exist_ok=True)
    found = {}
    for style, ending in _ENDINGS.items():
        files = sorted(p for p in src.iterdir()
                       if p.suffix.lower() in (".otf", ".ttf") and p.stem.endswith(ending))
        if not files:
            raise FileNotFoundError(f"no *{ending}.otf in {src}")
        found[style] = otf_to_ttf(files[0], out / (files[0].stem + ".ttf"))
    path = brand / "brand.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    d["fonts"] = {s: p.relative_to(brand).as_posix() for s, p in found.items()}
    path.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return found


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) in (2, 3) and args[0] == "convert":
        brand = Path(args[2]) if len(args) == 3 else brand_dir()
        for style, p in convert_folder(args[1], brand).items():
            print(f"{style:12} {p}")
        return 0
    print("usage: python -m export.brand convert FONT_DIR [BRAND_DIR]\n"
          f"brand folder now: {brand_dir()}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
