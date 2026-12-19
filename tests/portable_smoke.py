"""Check the teacher ZIP after extraction, offline and with JavaScript disabled."""

import base64
import io
import json
import re
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/wuxi"))
from classroom import ASSIGNMENTS, parse_plan
from portable import PLAN, PRACTICE, PROMPT, START

if not __debug__:
    raise RuntimeError("Run without -O")


def inspect_handout(page, start, count):
    page.goto(start.as_uri())
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert page.locator("section").count() == count
    assert page.locator(".gallery figure").count() >= 19
    for i in range(count):
        page.locator("section button.still").nth(i).click()
        shown = page.locator("section [popover]").nth(i)
        expect(shown).to_be_visible()
        assert shown.locator("[role=img]").evaluate(
            "el => getComputedStyle(el).backgroundImage.startsWith('url(\"data:image/jpeg;base64,')"
        )
        page.keyboard.press("Escape")
        expect(shown).to_be_hidden()
        page.locator(".next").nth(i).click()
        assert page.url.endswith("#practice" if i + 1 == count else f"#shot-{i + 2}")
    for summary, block in zip(
        page.locator("summary").all(), page.locator("pre").all(), strict=True
    ):
        summary.click()
        expect(block).to_be_visible()
    page.locator("nav a[href='#views']").click()
    for f in page.locator(".gallery figure").all():
        f.locator(".still").click()
        expect(f.locator("[popover]")).to_be_visible()
        f.locator("[popover] button").click()
        expect(f.locator("[popover]")).to_be_hidden()


def exercise(browser, base, width, height, matches):
    page = browser.new_page(offline=True, viewport={"width": width, "height": height})
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: requests.append(r.url) if r.url.startswith("http") else None,
    )
    # Exercise manual copy without touching the system clipboard.
    page.add_init_script(
        "Object.defineProperty(navigator,'clipboard',{value:undefined})"
    )
    page.goto((base / START).as_uri())
    page.get_by_role("link", name="粘贴回答并核对中轴题").click()
    expect(page.locator("#prompt")).to_have_value(
        (base / PROMPT).read_text(encoding="utf8")
    )
    page.locator("#copy").click()
    expect(page.locator("#hint")).to_contain_text("已选中全文")
    assert page.locator("#prompt").evaluate(
        "el=>el.selectionEnd-el.selectionStart===el.value.length"
    )
    shots = [{"地点": name, "光照": light} for name, light in ASSIGNMENTS["axis"]]
    raw = json.dumps({"shots": shots}, ensure_ascii=False)
    for bad in (
        "",
        "not json",
        "[]",
        raw.replace("南门", "西大门"),
        raw.replace("日间", "雪景"),
        raw.replace('"shots"', '"shots":[], "shots"'),
        raw.replace('"南门"', '"南门","地点":"南门"'),
        raw.replace('"南门"', '"南门","extra":"x"'),
        raw.replace('"南门"', '"<script>"'),
        raw + raw,
        " " * 8200 + raw,
    ):
        page.locator("#reply").fill(bad)
        page.locator("#check").click()
        expect(page.locator("#outcome")).to_have_attribute("data-state", "error")
        expect(page.locator("#next")).to_be_hidden()
    answer = "```json\n" + raw + "\n```"
    page.locator("#reply").fill(answer)
    page.locator("#check").click()
    expect(page.locator("#outcome")).to_contain_text("核对通过")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    with page.expect_download() as event:
        page.locator("#save").click()
    assert event.value.path().read_text(encoding="utf8") == answer
    if matches:
        page.locator("#next").click()
        expect(page).to_have_url((base / START).as_uri() + "#shot-1")
    else:
        expect(page.locator("#next")).to_be_hidden()
    assert not errors and not requests, (errors, requests)
    page.close()
    print("OFFLINE_PRACTICE_OK", width, height)


def check(path):
    expected = {
        START,
        PLAN,
        PRACTICE,
        PROMPT,
        "上课先读.txt",
        "index.html",
        "lite.html",
        "maps/2d_map_labeled.png",
    }
    with tempfile.TemporaryDirectory(prefix="无锡 课堂 ") as directory:
        base = Path(directory)
        with ZipFile(path) as z:
            assert set(z.namelist()) == expected and len(z.namelist()) == len(expected)
            assert z.testzip() is None
            z.extractall(base)
        shots = parse_plan((base / PLAN).read_text(encoding="utf8"))
        count = len(shots)
        matches = [(s["地点"], s["光照"]) for s in shots] == ASSIGNMENTS["axis"]
        source = (base / START).read_text(encoding="utf8")
        assert "<script" not in source.lower()
        images = re.findall(r"url\(data:image/jpeg;base64,([a-zA-Z0-9+/=]+)\)", source)
        assert len(images) >= 19 + count
        for buf in images:
            with Image.open(io.BytesIO(base64.b64decode(buf, validate=True))) as image:
                image.load()
        for url in re.findall(r'href="([^"]+)"', source):
            assert (
                f'id="{url[1:]}"' in source if url.startswith("#") else url in expected
            )
        with sync_playwright() as pw:
            for channel in [None, *sys.argv[2:]]:
                browser = pw.chromium.launch(channel=channel)
                try:
                    for w, h in [(1366, 768)] if channel else [(390, 844), (1440, 900)]:
                        page = browser.new_page(
                            offline=True,
                            java_script_enabled=False,
                            viewport={"width": w, "height": h},
                        )
                        page.set_default_timeout(10000)
                        inspect_handout(page, base / START, count)
                        page.close()
                        print("HANDOUT_OK", channel or "Chromium", w, h)
                        exercise(browser, base, w, h, matches)
                    for name in ("index.html", "lite.html"):
                        page = browser.new_page(
                            offline=True, viewport={"width": 1366, "height": 768}
                        )
                        page.goto((base / name).as_uri())
                        expect(page.locator("canvas[data-ready=true]")).to_be_visible(
                            timeout=23000
                        )
                        search = page.get_by_role("searchbox")
                        search.fill("梅园餐厅入口")
                        search.press("Enter")
                        expect(page.locator("#info h2")).to_have_text("梅园餐厅")
                        page.get_by_role("button", name="查看近景").click()
                        expect(page.locator("#caption")).to_have_text("梅园餐厅入口")
                        page.close()
                        print("OFFLINE_3D_OK", channel or "Chromium", name)
                finally:
                    browser.close()
    print("PORTABLE_SMOKE_OK", len(images), "embedded images")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
