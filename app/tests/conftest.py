import sys
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
PAGE = (APP / "static" / "index.html").as_uri() + "#browser"


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="msedge")
        except Exception:  # noqa: BLE001 - a Mac has no Edge
            b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    """The app's page, first opened, on an Arabic computer: it must still open in English."""
    context = browser.new_context(viewport={"width": 1320, "height": 860}, locale="ar-SA")
    page = context.new_page()
    page.set_default_timeout(4000)
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.goto(PAGE)
    page.wait_for_function("!!window.mizanLast")
    yield page
    assert page.errors == []
    context.close()
