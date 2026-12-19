"""Run after a --web build: python tests/viewer_smoke.py build/index.html."""

import argparse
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

    search.fill("南门门卫")
    expect(page.locator("#results button")).to_have_count(2)
    expect(page.locator("#results")).to_contain_text("西侧门卫")
    expect(page.locator("#results")).to_contain_text("东侧门卫")

    def locate(query, name):
        search.fill(query)
        search.press("Enter")
        expect(page.locator("#info h2")).to_have_text(name)
        expect(page.locator("#results")).to_be_hidden()
        assert page.evaluate("""() => {
            const box = s => document.querySelector(s).getBoundingClientRect();
            return box('#info').bottom <= box('nav').top &&
                   box('#info').right <= box('aside').left &&
                   box('#info').top > box('#search').bottom;
        }"""), query

    def frame():
        # Only compare the model, not the changing captions and controls.
        return page.screenshot(
            clip={
                "x": width // 2 - 80,
                "y": height // 2 - 120,
                "width": 160,
                "height": 140,
            }
        )

    for query, name, basis in (
        ("李园11号", "李园拾壹号", ""),
        ("梅园三号", "梅园叁号", "施工照"),
        ("科教南区", "科教中心南区", "东翼接缝及立面待核"),
        ("智能制造实训中心", "智能制造工程实训中心", "立面及交付待核"),
        ("协同创新", "协同创新中心", "交付状态待核"),
        ("桃园运动馆", "桃园运动馆", "立面待核"),
    ):
        locate(query, name)
        expect(page.locator("#detail")).to_be_hidden()
        if basis:
            expect(page.locator("#basis")).to_contain_text(basis)
    page.get_by_role("button", name="关闭建筑信息").click()
    page.locator("#popular").get_by_text("梅园全景").click()
    expect(page.locator("#preview")).to_have_text("梅园餐厅与学生公寓")
    overview = frame()
    page.locator("#sides").get_by_text("餐厅入口").click()
    expect(page.locator("#preview")).to_have_text("梅园餐厅入口")
    assert frame() != overview
    before = frame()
    page.locator("#plus").click()
    assert frame() != before, "3D zoom did not change the entrance view"
    page.locator("#minus").click()

    images = set()
    library_frames = set()
    for query, name, caption, tab, evidence in (
        ("图书馆入口", "图书馆", "图书馆入口", "主入口", ""),
        ("临湖面", "图书馆", "图书馆与明湖", "临湖面", ""),
        ("通往勤学楼", "图书馆", "图书馆至勤学楼", "通往勤学楼", "室内连通待核"),
        ("南大门", "南门", "南门中轴", "中轴", "人物示意"),
        ("南门西侧保安室", "南门", "南门西侧门卫", "西侧门卫", "非现场照片"),
        ("东侧门卫室", "南门", "南门东侧门卫", "东侧门卫", "非现场照片"),
        ("西门", "西大门", "西大门", "", "尺寸为估算"),
        ("东大门", "东门", "东门与实训中心", "", "开放情况"),
        ("梅园食堂入口", "梅园餐厅", "梅园餐厅入口", "餐厅入口", "朝向为示意"),
        ("梅园全景", "梅园餐厅", "梅园餐厅与学生公寓", "梅园全景", "实拍"),
        ("东门新楼", "科教中心北区", "科教中心与东门新楼", "", "立面未核实"),
        ("勤学楼", "勤学楼", "勤学楼", "", ""),
        ("体育馆", "体育馆", "体育馆", "", "双馆"),
        ("桃园操场", "桃园田径场", "桃园田径场与运动馆", "", "影像"),
        ("主看台", "主看台", "主体育场看台", "", ""),
        ("ACTIVITY", "大学生活动中心", "大学生活动中心", "", ""),
        ("李园4号", "李园肆号", "李园学生公寓", "", ""),
        ("HALL", "滨江大礼堂", "滨江大礼堂", "", ""),
        ("TRACK_E", "主体育场", "主体育场与看台", "", "第八道"),
    ):
        locate(query, name)
        if name == "图书馆":
            library_frames.add(frame())
        if tab:
            expect(page.locator('#sides [aria-pressed="true"]')).to_have_text(tab)
        else:
            expect(page.locator("#sides")).to_be_hidden()
        page.get_by_role("button", name="查看近景").click()
        expect(page.get_by_role("dialog", name=caption, exact=True)).to_be_visible()
        expect(page.locator("#picture footer")).to_contain_text("非实景")
        if evidence:
            expect(page.locator("#evidence")).to_contain_text(evidence)
            expect(page.locator("#basis")).to_contain_text(evidence)
        closeup = page.get_by_role("button", name="缩放近景")
        assert closeup.evaluate(
            "async img=>{await img.decode();return img.naturalWidth>0}"
        )
        images.add(closeup.evaluate("img=>img.src"))
        if tab == "主入口":
            closeup.click()
            expect(closeup).to_have_attribute("aria-pressed", "true")
            page.keyboard.press("Escape")
        else:
            page.get_by_role("button", name="关闭近景").click()
        expect(page.locator("#picture")).to_be_hidden()
    assert len(images) == 19
    assert len(library_frames) == 3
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


def portfolio(browser, path, width, height, downloads=None):
    page = browser.new_page(
        viewport={"width": width, "height": height},
        offline=True,
        java_script_enabled=False,
    )
    page.goto(path.as_uri())
    shots = page.locator('a[href^="renders/detail_"]').evaluate_all(
        "links=>links.map(a=>a.getAttribute('href'))"
    )
    assert len(set(shots)) == 21, shots
    expect(page.locator('a[href="renders/detail_LibraryEntry.png"]')).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert page.evaluate(
        "Array.from(document.images).every(im=>im.complete && im.naturalWidth>0)"
    )
    for link in page.locator("a[href]").all():
        href = link.get_attribute("href")
        root = (
            downloads
            if downloads and href.endswith((".blend", ".glb"))
            else path.parent
        )
        assert (root / href).is_file(), href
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
    page.get_by_role("link", name="查看建模说明").click()
    expect(page).to_have_url(path.with_name("00_作品导览.html").as_uri() + "#resources")
    expect(page.locator("#resources")).to_be_in_viewport()
    page.close()
    print(width, height, "lesson OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    parser.add_argument(
        "--downloads",
        type=Path,
        help="Check linked model files in a separate build tree",
    )
    args = parser.parse_args()
    path = args.page.resolve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        for viewport in ((390, 844), (1440, 900)):
            check(browser, path, *viewport)
            if path.with_name("00_课堂演示.html").is_file():
                lesson(browser, path.with_name("00_课堂演示.html"), *viewport)
            if path.with_name("00_作品导览.html").is_file():
                portfolio(
                    browser,
                    path.with_name("00_作品导览.html"),
                    *viewport,
                    downloads=args.downloads,
                )
        browser.close()
