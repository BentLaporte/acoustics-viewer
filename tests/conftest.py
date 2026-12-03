"""Shared test setup."""
import pytest


@pytest.fixture(autouse=True)
def no_local_brand(tmp_path_factory, monkeypatch):
    """Reports in tests never use the brand folder of the computer they run on (company name,
    logo, fonts: export/brand.py), so they look the same everywhere. Tests of the brand pass
    their own Brand."""
    monkeypatch.setenv("REPORT_BRAND_DIR", str(tmp_path_factory.mktemp("no-brand")))
