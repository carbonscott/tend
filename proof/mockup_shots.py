#!/usr/bin/env python3
"""Screenshot three mockup boards' terminals from docs/mockup/index.html for the mockup-vs-real pairs.

    <venv>/bin/python proof/mockup_shots.py proof/evidence
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve() / "mockup"
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 1000}, device_scale_factor=2)
    pg.goto((REPO / "docs" / "mockup" / "index.html").as_uri())
    pg.wait_for_timeout(1500)
    for bid in ("today", "daily", "meeting"):
        pg.locator(f"#{bid} .board > div > div:nth-child(2)").screenshot(path=str(OUT / f"{bid}.png"))
        print("mockup", bid)
    b.close()
