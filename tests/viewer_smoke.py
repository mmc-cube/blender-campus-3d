"""Run after a --web build: python tests/viewer_smoke.py build/index.html."""

import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(browser, path, width, height):
    page = browser.new_page(viewport={"width": width, "height": height}, offline=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "console", lambda msg: errors.append(msg.text) if msg.type == "error" else None
    )
    page.set_default_timeout(20000)
    page.goto(path.as_uri())
    expect(page.locator("canvas[data-ready=true]")).to_be_visible(timeout=20000)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert page.locator("nav").evaluate("el=>el.scrollWidth <= el.clientWidth + 1")
    search = page.get_by_role("searchbox")
    search.fill("没有这栋楼")
    expect(page.get_by_text("没有匹配的地点，请换个关键词")).to_be_visible()
    search.fill("南门")
    search.evaluate(
        "el=>el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true,bubbles:true}))"
    )
    expect(search).to_have_value("南门")
    search.fill("李园11号")
    search.press("Enter")
    expect(page.get_by_role("heading", name="李园拾壹号")).to_be_visible()
    expect(page.get_by_role("button", name="查看近景")).to_be_hidden()
    page.get_by_role("button", name="关闭建筑信息").click()
    page.get_by_role("button", name="图书馆", exact=True).click()
    expect(page.get_by_role("heading", name="图书馆")).to_be_visible()
    search.fill("图书馆入口")
    search.press("Enter")
    side = page.get_by_role("button", name="主入口")
    expect(side).to_have_attribute("aria-pressed", "true")
    page.get_by_role("button", name="查看近景").click()
    expect(page.get_by_role("dialog", name="图书馆入口")).to_be_visible()
    assert page.locator("#picture img").evaluate(
        "async img=>{await img.decode();return img.naturalWidth>0}"
    )
    page.get_by_role("button", name="关闭近景").click()
    entry_frame = page.locator("canvas").screenshot()
    page.get_by_role("button", name="临湖面").click()
    expect(side).to_have_attribute("aria-pressed", "false")
    assert page.locator("canvas").screenshot() != entry_frame, "View did not turn"
    page.get_by_role("button", name="查看近景").click()
    expect(page.get_by_role("dialog", name="图书馆与明湖")).to_be_visible()
    closeup = page.get_by_role("button", name="缩放近景")
    assert closeup.evaluate(
        "async img => { await img.decode(); return img.naturalWidth > 0 }"
    )
    closeup.click()
    expect(closeup).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_be_hidden()
    expect(page.get_by_role("heading", name="图书馆")).to_be_visible()
    for query, caption in (
        ("ACTIVITY", "大学生活动中心"),
        ("李园4号", "李园学生公寓"),
        ("SOUTH_GATE", "南门中轴"),
        ("HALL", "滨江大礼堂"),
        ("TRACK_E", "主体育场与看台"),
    ):
        search.fill(query)
        search.press("Enter")
        expect(page.locator("#sides")).to_be_hidden()
        page.get_by_role("button", name="查看近景").click()
        expect(page.locator("#caption")).to_have_text(caption)
        assert closeup.evaluate(
            "async img=>{await img.decode();return img.naturalWidth>0}"
        )
        page.get_by_role("button", name="关闭近景").click()
    page.get_by_role("combobox", name="光照").select_option(label="夜景")
    expect(page.locator("body")).to_have_attribute("data-mode", "夜景")
    for label in ("放大", "缩小", "地图"):
        page.get_by_role("button", name=label, exact=True).click()
    expect(page.get_by_role("dialog")).to_be_visible()
    assert page.locator("#plan img").evaluate("img => img.naturalWidth") == 2400
    page.locator("#plan img").click()
    expect(page.locator("#mapzoom")).to_be_checked()
    assert page.locator("#plan img").evaluate(
        "img=>img.clientWidth === img.naturalWidth"
    )
    page.get_by_role("button", name="关闭地图").click()
    page.get_by_role("button", name="全校").click()
    expect(page.locator("#info")).to_be_hidden()
    # The library roof is just northwest of center in the Wuxi home camera.
    if width == 1440:
        page.mouse.click(592, 395)
        expect(page.locator("#info h2")).to_have_text("图书馆")
    assert not errors, errors
    page.close()
    print(width, height, "offline OK")


def portfolio(browser, path, width, height):
    page = browser.new_page(
        viewport={"width": width, "height": height},
        offline=True,
        java_script_enabled=False,
    )
    page.goto(path.as_uri())
    assert page.locator(".work").count() == 9
    expect(page.locator('a[href="renders/detail_LibraryEntry.png"]')).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert page.evaluate(
        "Array.from(document.images).every(im=>im.complete && im.naturalWidth>0)"
    )
    for link in page.locator("a[href]").all():
        href = link.get_attribute("href")
        assert (path.parent / href).is_file(), href
    page.get_by_role("link", name="进入三维导览").click()
    expect(page.locator("#flat")).to_be_visible()
    page.close()
    print(width, height, "no-script portfolio OK")


def lesson(browser, path, width, height):
    page = browser.new_page(
        viewport={"width": width, "height": height},
        offline=True,
        java_script_enabled=False,
    )
    page.goto(path.as_uri())
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    cards = page.locator("main section")
    assert 1 <= cards.count() <= 6
    for i, card in enumerate(cards.all()):
        assert card.locator("img").evaluate("im=>im.complete && im.naturalWidth>0")
        card.locator("div a").click()
        expect(page).to_have_url(path.as_uri() + f"#shot-{(i + 1) % cards.count() + 1}")
    page.close()
    print(width, height, "lesson OK")


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for viewport in ((390, 844), (1440, 900)):
            check(browser, path, *viewport)
            if path.with_name("00_课堂演示.html").is_file():
                lesson(browser, path.with_name("00_课堂演示.html"), *viewport)
            if path.with_name("00_作品导览.html").is_file():
                portfolio(browser, path.with_name("00_作品导览.html"), *viewport)
        browser.close()
