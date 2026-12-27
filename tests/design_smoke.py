"""Test the generated Pages site without real analytics, CDN or speech calls.
Usage: python -B tests/design_smoke.py [screenshot_directory]
Requirements: Python and Playwright with Chromium (Chrome on Windows preferred).
"""
import html
import json
import mimetypes
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://cisey.github.io/phrasalverbs/'
CDN = 'https://cdn.jsdelivr.net/npm/fuse.js@7.0.0/dist/fuse.min.js'
# The existing local asset contains the same Fuse 7.0.0 runtime followed by
# PaperMod's separate search UI IIFE. Use only the runtime for the CDN fixture.
FUSE = (ROOT / 'assets/js/search.js').read_text(encoding='utf-8').split(
    '\n;\n(()=>{var i,e=null', 1
)[0]
assert 'K.version="7.0.0"' in FUSE and FUSE.rstrip().endswith('.Fuse=t();')
INDEX = json.loads((ROOT / 'index.json').read_text(encoding='utf-8'))
EXCLUDED = ['/ara/', '/hakkimizda/', '/iletisim/', '/gizlilik-politikasi/', '/kullanim-sartlari/']

def target_word(item):
    title = html.unescape(item.get('title', ''))
    return re.sub(r'^["‘‘’]+|["‘‘’]+$', '', re.sub(r'\s+ne demek\?.*$', '', title, flags=re.I)).strip().upper()

def eligible(item):
    url = item.get('permalink', '')
    w = target_word(item)
    return '/phrasal-verbs/' in url and item.get('description') and not any(x in url for x in EXCLUDED) and re.fullmatch(r'[A-Z\s-]+', w) and 4 <= len(w) <= 24

TARGET = next(target_word(x) for x in INDEX if eligible(x))

def route_site(route):
    url = route.request.url
    if url == CDN:
        return route.fulfill(status=200, content_type='application/javascript', body=FUSE)
    if url.startswith(BASE):
        path = unquote(urlsplit(url).path).removeprefix('/phrasalverbs/')
        resource = (ROOT / path).resolve()
        if not resource.is_relative_to(ROOT):
            return route.abort()
        if resource.is_dir():
            resource = resource / 'index.html'
        if resource.is_file():
            content_type = mimetypes.guess_type(resource.name)[0] or 'application/octet-stream'
            if content_type in ('text/html', 'text/css', 'application/javascript', 'text/javascript', 'application/json'):
                content_type += '; charset=utf-8'
            return route.fulfill(status=200, content_type=content_type, body=resource.read_bytes())
        return route.fulfill(status=404, body='')
    route.abort()  # pre-existing analytics, ads, and other external requests

def check_width(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), page.url

def check_theme(page, dark):
    want = 'dark' if dark else 'light'
    page.wait_for_function("document.getElementById('theme-toggle').hasAttribute('aria-pressed')")
    assert page.locator('html').get_attribute('data-theme') == want
    assert page.locator('#theme-toggle').get_attribute('aria-pressed') == str(dark).lower()
    assert page.evaluate('localStorage.getItem("pref-theme")') == want
    assert page.locator('body').evaluate('x=>getComputedStyle(x).backgroundColor') == (
        'rgb(20, 27, 25)' if dark else 'rgb(245, 245, 241)'
    )
    check_width(page)

def image(page, name):
    if len(sys.argv) > 1:
        page.screenshot(path=str(Path(sys.argv[1]) / (name+'.png')), full_page=False, animations='disabled')

with sync_playwright() as p:
    executable = os.environ.get('CHROME_PATH')
    if not executable and os.name == 'nt':
        chrome = Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        executable = str(chrome) if chrome.exists() else None
    browser = p.chromium.launch(executable_path=executable, headless=True, args=['--host-resolver-rules=MAP * ~NOTFOUND'])
    for width in (320, 390, 1366):
        ctx = browser.new_context(viewport={'width':width, 'height':860}, color_scheme='light', service_workers='block')
        ctx.route('**/*', route_site)
        ctx.add_init_script("""Math.random=()=>0; window.speechCalls=[];
            Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class{constructor(t){this.text=t}}});
            Object.defineProperty(window,'speechSynthesis',{value:{speak:u=>speechCalls.push({text:u.text,lang:u.lang})}});
        """)
        page = ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(BASE)
        page.wait_for_function("document.getElementById('daily-pv-title').textContent !== 'Yükleniyor...'")
        assert 'Bağlantı Hatası' not in page.locator('#daily-pv-title').inner_text()
        page.locator('#theme-toggle').focus()
        page.keyboard.press('Space')
        check_theme(page, True)
        page.locator('#home-search-input').fill('back off')
        page.locator('#home-search-results .search-result').first.wait_for()
        assert any('back-off/' in x for x in page.locator('.search-result').evaluate_all('els=>els.map(e=>e.href)'))
        page.locator('.pv-hero-title').click()
        assert page.locator('#home-search-results').inner_text() == ''
        page.locator('#pv-shuffle-btn').click()
        assert page.locator('#daily-pv-label').text_content() == 'Rastgele Kelime'
        assert page.locator('#daily-pv-link').get_attribute('href').startswith(BASE)
        image(page,f'home-{width}-dark')
        page.locator('#theme-toggle').click()
        check_theme(page, False)
        image(page,f'home-{width}-light')
        page.locator('.pv-action-card').first.click()
        check_theme(page, False)
        assert page.locator('.pv-chip').count()==4418
        page.locator('.az-link[href="#harf-B"]').click()
        assert page.url.endswith('#harf-B')
        page.locator('#pv-quick-filter').fill('back off')
        assert page.locator('.pv-chip:visible').count() >= 1
        assert page.locator('.pv-chip:visible').count() < 4418
        page.locator('#pv-quick-filter').fill('zzzzxxxx999')
        assert page.locator('#pv-empty-msg').is_visible()
        page.locator('#pv-quick-filter').fill('back off')
        page.locator('.pv-chip[href$="/back-off/"]').click()
        check_theme(page,False)
        assert page.locator('.post-content .custom-card').count() >= 3
        page.locator('button[title="Dinle"]').click()
        assert page.evaluate('speechCalls') == [{'text':'back off','lang':'en-US'}]
        image(page,f'detail-{width}-light')
        page.locator('#theme-toggle').click()
        check_theme(page, True)
        image(page,f'detail-{width}-dark')
        page.goto(BASE+'phrasal-verbs/ara/?q=back%20off')
        check_theme(page,True)
        page.locator('.pv-search-item').first.wait_for()
        assert any('back-off/' in x for x in page.locator('.pv-search-item').evaluate_all('els=>els.map(e=>e.href)'))
        page.locator('#page-search-input').fill('zzzzxxxx999')
        assert '0 sonuc' in page.locator('#page-search-meta').inner_text().replace('ç','c')
        page.goto(BASE)
        for a in page.locator('.pv-pill').evaluate_all('els=>els.map(x=>x.href)'):
            page.goto(a);check_theme(page,True)
            assert page.locator('.pv-chip').count()>0
            page.locator('#pv-quick-filter').fill('zzzzxxxx999')
            assert page.locator('#pv-empty-msg').is_visible()
        page.goto(BASE+'oyun/')
        check_theme(page, True)
        page.locator('.hm-btn').first.wait_for()
        assert page.locator('.hm-btn').count()==26
        assert page.locator('.hm-btn').first.bounding_box()['height'] >= 44
        assert page.locator('.hm-btn').first.bounding_box()['width'] >= 44
        # Existing actual game data, deterministic selection; win, theme, loss, new round.
        for letter in dict.fromkeys(c for c in TARGET if c.isalpha()):
            page.keyboard.press(letter)
        assert page.locator('.hm-msg').get_attribute('class').endswith('win')
        assert page.locator('#hm-score').inner_text()=='10'
        assert page.locator('#hm-streak').inner_text()=='1'
        page.locator('#theme-toggle').click();check_theme(page,False)
        assert page.locator('#hm-score').inner_text()=='10'
        page.locator('#hm-new-btn').click()
        wrong=[x for x in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if x not in TARGET]
        for letter in wrong[:6]:
            page.locator('.hm-btn').filter(has_text=re.compile('^'+letter+'$')).click()
        assert page.locator('.hm-msg').get_attribute('class').endswith('lose')
        assert page.locator('#hm-streak').inner_text()=='0'
        assert page.locator('#hm-detail-link').is_visible()
        page.keyboard.press('Enter')
        assert not page.locator('#hm-detail-link').is_visible()
        image(page,f'game-{width}-light')
        page.locator('#theme-toggle').click();check_theme(page,True)
        image(page,f'game-{width}-dark')
        assert not errors, errors
        ctx.close()
        print(f'{width}px: both themes, keyboard, home/search, A-Z/all four tags, empty result, detail and mock speech, game win/loss/reset and theme preservation')
    browser.close()
