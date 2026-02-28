from playwright.async_api import async_playwright


async def take_screenshot(url: str) -> bytes:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url)
        screenshot = await page.screenshot()
        await browser.close()
        return screenshot


async def scrape_text(url: str) -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url)
        title = await page.title()
        text = await page.inner_text("body")
        await browser.close()
        return {"title": title, "text": text[:5000]}


async def click_and_scrape(url: str, selector: str) -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url)
        await page.click(selector)
        await page.wait_for_load_state("networkidle")
        title = await page.title()
        text = await page.inner_text("body")
        await browser.close()
        return {"title": title, "text": text[:5000]}
