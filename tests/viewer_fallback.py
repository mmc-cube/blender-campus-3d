"""Offline regressions for restricted / preview browsers. Usage: python tests/viewer_fallback.py build/index.html"""

import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

url = Path(sys.argv[1]).resolve().as_uri()
no_workers = """
window.Worker = class { constructor(){throw Error("Workers disabled")} };
window.WebAssembly = undefined;
"""
scenarios = [
    ("restricted", no_workers, None),
    ("compat", no_workers + "window.DecompressionStream = undefined;", None),
    (
        "lite",
        no_workers
        + "window.DecompressionStream=class {constructor(){throw Error('unwanted gzip')}};",
        None,
    ),
    ("standalone", no_workers, None),
    ("no-js", "", "三维互动需要浏览器运行脚本"),
    (
        "lite-no-gl",
        "HTMLCanvasElement.prototype.getContext = () => null;",
        "启动 WebGL 2",
    ),
    ("no-gl", "HTMLCanvasElement.prototype.getContext = () => null;", "启动 WebGL 2"),
    (
        "bad-data",
        """
const read = Object.getOwnPropertyDescriptor(Node.prototype,'textContent').get;
Object.defineProperty(HTMLScriptElement.prototype,'textContent',{get(){
  return this.id==='data' ? '{' : read.call(this);
}});
""",
        "读取页面数据",
    ),
    (
        "frame",
        "WebGL2RenderingContext.prototype.drawElements = () => {throw Error('GPU failure')};",
        "绘制校园首帧",
    ),
    (
        "silent",
        """
window.DecompressionStream = class extends TransformStream {
  constructor() { super({flush(){return new Promise(()=>{});}}); }
};
""",
        "等待超时",
    ),
]

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=sys.argv[2] if len(sys.argv) > 2 else None)
    for key, code, expected in scenarios:
        page = browser.new_page(
            offline=True,
            java_script_enabled=key != "no-js",
            viewport={"width": 960, "height": 720},
        )
        errors = []
        page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
        if code:
            page.add_init_script(code)
        if key in ("standalone", "lite-no-gl"):
            page.goto(Path(sys.argv[1]).resolve().with_name("lite.html").as_uri())
        else:
            page.goto(url + ("?lite=1" if key == "lite" else ""))
        if expected is None:
            expect(page.locator("#campus[data-ready=true]")).to_be_visible(
                timeout=20000
            )
            assert (page.locator("body").get_attribute("data-lite") == "true") == (
                key in ("lite", "standalone")
            )
            expect(page.locator("#status")).to_be_hidden()
            page.get_by_role("button", name="图书馆", exact=True).click()
            expect(page.get_by_role("heading", name="图书馆")).to_be_visible()
        else:
            expect(page.locator("#stage")).to_contain_text(
                expected, timeout=25000 if key == "silent" else 5000
            )
            if key in ("no-gl", "lite-no-gl"):
                expect(page.locator("#retry")).to_be_hidden()
            elif key != "no-js":
                expect(page.locator("#retry")).to_be_visible()
            page.get_by_role("link", name="查看导览图").click()
            expect(page.locator("#plan img")).to_be_visible()
            page.get_by_role("button", name="关闭地图").click()
            expect(page.locator("#plan")).to_be_hidden()
            if key == "silent":
                # Leave the hang in place for the retry: the fallback must not touch gzip.
                page.locator("#retry").click()
                expect(page.locator("body")).to_have_attribute("data-lite", "true")
                expect(page.locator("#campus[data-ready=true]")).to_be_visible(
                    timeout=15000
                )
                page.get_by_role("button", name="图书馆", exact=True).click()
                expect(page.get_by_role("heading", name="图书馆")).to_be_visible()
        assert not errors, (key, errors)
        print(key, "OK")
        page.close()
    browser.close()
