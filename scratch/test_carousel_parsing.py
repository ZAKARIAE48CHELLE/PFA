import re
import random
import time
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
]

url = "https://www.amazon.fr/-/en/gp/new-releases/?ref_=nav_cs_newreleases"

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    context = browser.new_context(user_agent=random.choice(UA_POOL))
    page = context.new_page()
    try:
        print("Navigating to Amazon...")
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(3)
        html = page.content()
    except Exception as e:
        print("Playwright failed:", e)
        html = ""
    finally:
        browser.close()

if html:
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select("li.a-carousel-card")
    print(f"Found {len(cards)} carousel cards.")
    
    for idx, card in enumerate(cards[:3]):
        print(f"\n--- Card {idx+1} ---")
        # Let's inspect the entire card HTML structure
        print(card.prettify()[:2000])
        
        # Test selectors
        a_tag = card.select_one("a.a-link-normal")
        href = a_tag["href"] if a_tag else "No a tag"
        print("Link href:", href)
        
        # Title selectors
        title_el = card.select_one(".p13n-sc-truncate") or card.select_one("div.p13n-sc-truncate-desktop-type2") or card.select_one("a.a-link-normal span")
        title = title_el.get_text(strip=True) if title_el else "No title element"
        print("Title:", title)
        
        # Price selectors
        price_el = card.select_one("span.a-color-price") or card.select_one("[class*='p13n-sc-price']")
        price_str = price_el.get_text(strip=True) if price_el else "No price element"
        print("Price str:", price_str)
        
        # Rating selectors
        rating_el = card.select_one(".a-icon-alt")
        rating = rating_el.get_text(strip=True) if rating_el else "No rating element"
        print("Rating:", rating)
        
        # Image selectors
        img_el = card.select_one("img.p13n-product-image") or card.select_one("img")
        img_src = img_el.get("src") or img_el.get("data-a-dynamic-image") if img_el else "No image element"
        print("Image source:", img_src)
