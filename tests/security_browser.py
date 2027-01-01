"""Offline real-browser regression; CHROME_PATH optionally points to Chromium.
No actual site or account is visited. Synthetic inert markers only.
"""
import json
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://phrasalverb.org"
VALID = ORIGIN + "/phrasal-verbs/find-out/"
TITLE = "Find <mark data-security-marker='title'>out</mark>"
DESCRIPTION = "Bir şeyi <mark data-security-marker='meaning'>öğrenmek</mark>"
RECORD = {"title": TITLE, "description": DESCRIPTION, "summary": "", "permalink": VALID}
GAME = {**RECORD, "title": "find out"}
BAD = [
    {"title": "find out", "description": "bad", "summary": "", "permalink": url}
    for url in [
        "javascript:/*/phrasal-verbs/fake/*/0",
        "https://phrasalverb.org.evil.invalid/phrasal-verbs/fake/",
        "https://phrasalverb.org@evil.invalid/phrasal-verbs/fake/",
        "http://phrasalverb.org/phrasal-verbs/fake/",
        "https://phrasalverb.org/phrasal-verbs/a%2Fb/",
    ]
]
SEARCH = (ROOT / "assets/js/search.js").read_text(encoding="utf-8")
FUSE = SEARCH.split("\n;\n(()=>{function safeSearchUrl", 1)[0]
assert 'K.version="7.0.0"' in FUSE
HOME = (ROOT / "index.html").read_text(encoding="utf-8")
GAME_PAGE = (ROOT / "oyun/index.html").read_text(encoding="utf-8")
HTML_SEARCH = '<div id="searchbox"><input id="searchInput"><ul id="searchResults"></ul></div><script src="/assets/js/search.js"></script>'

def route_site(route, records):
    url = route.request.url
    if url.startswith("https://cdn.jsdelivr.net/npm/fuse.js@"):
        route.fulfill(content_type="text/javascript", body=FUSE)
    elif url in (ORIGIN+"/phrasal-verbs/index.json", ORIGIN+"/index.json"):
        route.fulfill(content_type="application/json", body=json.dumps(records))
    elif url == ORIGIN+"/assets/js/search.js":
        route.fulfill(content_type="application/javascript", body=SEARCH)
    elif url == ORIGIN+"/":
        route.fulfill(content_type="text/html; charset=utf-8", body=HOME)
    elif url == ORIGIN+"/oyun/":
        route.fulfill(content_type="text/html; charset=utf-8", body=GAME_PAGE)
    elif url == ORIGIN+"/phrasal-verbs/ara/":
        route.fulfill(content_type="text/html; charset=utf-8", body=HTML_SEARCH)
    else:
        route.abort()

if __name__ == "__main__":
    with sync_playwright() as p:
        options = {"headless": True}
        if os.environ.get("CHROME_PATH"):
            options["executable_path"] = os.environ["CHROME_PATH"]
        browser = p.chromium.launch(**options)
        for width in (390, 1366):
            context = browser.new_context(viewport={"width": width, "height": 850})
            page = context.new_page()
            context.route("**/*", lambda route: route_site(route, [RECORD, *BAD]))
            page.goto(ORIGIN+"/")
            page.wait_for_function("document.getElementById('daily-pv-link').href.endsWith('/find-out/')")
            assert page.locator("#daily-pv-meaning").text_content() == DESCRIPTION
            assert page.locator("#daily-pv-title").text_content() == TITLE
            assert page.locator("[data-security-marker]").count() == 0
            page.locator("#home-search-input").fill("Find")
            page.wait_for_selector("a.search-result")
            assert page.locator("a.search-result").count() == 1
            assert page.locator("a.search-result").get_attribute("href") == VALID
            assert page.locator("a.search-result h3").text_content() == TITLE
            assert page.locator("[data-security-marker]").count() == 0

            page.goto(ORIGIN+"/phrasal-verbs/ara/")
            page.locator("#searchInput").fill("Find")
            page.wait_for_function("document.querySelectorAll('#searchResults a.entry-link').length === 1")
            assert page.locator("#searchResults a.entry-link").get_attribute("href") == VALID
            assert page.locator("[data-security-marker]").count() == 0
            context.close()

            context = browser.new_context(viewport={"width": width, "height": 850})
            context.route("**/*", lambda route: route_site(route, [GAME, *BAD]))
            page = context.new_page()
            page.goto(ORIGIN+"/oyun/")
            page.wait_for_selector(".hm-btn")
            assert "öğrenmek" in page.locator("#hm-hint").text_content()
            assert page.locator("[data-security-marker]").count() == 0
            for letter in set("FINDOUT"):
                page.keyboard.press(letter)
            page.wait_for_selector("#hm-detail-link", state="visible")
            assert page.locator("#hm-detail-link").get_attribute("href") == VALID
            context.close()
            print(f"PASS {width}: daily, search, full search, game, valid links and inert markers")
        browser.close()
