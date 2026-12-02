"""Smoke-test every dashboard page headlessly (T-C9). Skipped when pipeline outputs are absent."""

from pathlib import Path

import pytest

from ppc_optimizer.paths import PROCESSED

APP = Path(__file__).resolve().parents[1] / "app"
PAGES = ["Home.py", *sorted(p.name for p in (APP / "pages").glob("*.py"))]


@pytest.mark.skipif(
    not (PROCESSED / "recommendations.parquet").exists(), reason="run `make all` first"
)
@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_exceptions(page):
    from streamlit.testing.v1 import AppTest

    path = APP / page if page == "Home.py" else APP / "pages" / page
    at = AppTest.from_file(str(path), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
