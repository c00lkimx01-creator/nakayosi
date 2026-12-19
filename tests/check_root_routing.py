import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright

BASE_URL = os.environ.get("ROOT_TEST_URL", "http://localhost:8100")
SOURCE_ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS = Path("/tmp/browser/root-routing")
SCREENSHOTS.mkdir(parents=True, exist_ok=True)


async def wait_for_home(page):
    frame = page.frame_locator("#instanceFrame")
    await frame.locator("#home-page.active").wait_for(timeout=30000)
    accept = frame.get_by_role("button", name="同意して利用を開始")
    if await accept.count() and await accept.is_visible():
        await accept.click()
    close_event = frame.locator(".nd-close")
    if await close_event.count() and await close_event.is_visible():
        await close_event.click()
    return frame


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        page = await browser.new_page()
        # 当サイトはログイン済みのみ利用可（/login で 1123）。テストではログイン状態を先に作る
        await page.add_init_script("try{localStorage.setItem('nk_access_v1','1')}catch(e){}")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        await page.goto(BASE_URL + "/", wait_until="domcontentloaded")
        frame = await wait_for_home(page)
        assert page.url == BASE_URL + "/"
        await page.screenshot(path=str(SCREENSHOTS / "home.png"))

        await frame.locator('.nav-link[data-page="links"]').click()
        await frame.locator("#links-page.active").wait_for()
        assert page.url == BASE_URL + "/"
        await page.screenshot(path=str(SCREENSHOTS / "links.png"))

        await frame.locator('.nav-link[data-page="home"]').click()
        await frame.locator("#home-page.active").wait_for()
        assert page.url == BASE_URL + "/"

        await page.goto(BASE_URL + "/?route=links", wait_until="domcontentloaded")
        await wait_for_home(page)
        assert page.url == BASE_URL + "/"

        await page.goto(BASE_URL + "/home", wait_until="domcontentloaded")
        await wait_for_home(page)
        assert page.url == BASE_URL + "/"
        assert not errors, errors
        await browser.close()

    html = (SOURCE_ROOT / "index.html").read_text()
    for removed in ("ROUTE_PAGES", "pagePath", "routeUrl", "?route=", "studymath", "intro-splash"):
        assert removed not in html
    assert "location.replace('/');" in (SOURCE_ROOT / "404.html").read_text()
    print("PASS: root URL stays '/', internal navigation works, legacy paths and queries redirect to root")


asyncio.run(main())
