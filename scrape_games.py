"""
BoardGameGeek Scraper - Scrapes top 200 board game links from the ranking page.
"""

import asyncio
import json
import re
from playwright.async_api import async_playwright

def extract_game_id(url: str) -> str:
    match = re.search(r'/boardgame/(\d+)', url)
    return match.group(1) if match else ""

def extract_title_from_url(url: str) -> str:
    match = re.search(r'/boardgame/\d+/(.+)', url)
    if match:
        slug = match.group(1)
        return slug.replace('-', ' ').replace('_', ' ').title()
    return ""

async def scrape():
    base_url = "https://boardgamegeek.com/browse/boardgame"
    sort_param = "?sort=rank"
    all_games = []
    seen_ids = set()

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            headless=True,
        )

        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )

        # Scrape pages 1-2
        for page_num in range(1, 3):
            print(f"Loading page {page_num}...")

            if page_num == 1:
                url = f"{base_url}{sort_param}"
            else:
                url = f"{base_url}/page/{page_num}{sort_param}"

            page = await context.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(4)

            links = await page.query_selector_all("a[href*='/boardgame/']")
            new = 0
            for link in links:
                href = await link.get_attribute("href") or ""
                gid = extract_game_id(href)
                if not gid or gid in seen_ids:
                    continue
                seen_ids.add(gid)
                all_games.append({
                    "title": extract_title_from_url(href) or f"Game {gid}",
                    "url": f"https://boardgamegeek.com{href}" if href.startswith("/") else href,
                    "game_id": gid,
                })
                new += 1

            print(f"  {new} new games (total: {len(all_games)})")
            await page.close()

        await browser.close()

    return all_games[:200]

async def main():
    print("=== BGG Scraper ===\n")
    games = await scrape()

    for i, g in enumerate(games):
        g["rank"] = i + 1

    with open("scraped_games.json", "w", encoding="utf-8") as f:
        json.dump(games, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(games)} games to scraped_games.json")
    print("\nAll games:")
    for g in games:
        print(f"  {g['rank']:3}. {g['title']}")

asyncio.run(main())