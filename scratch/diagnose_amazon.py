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
headers = {
    "User-Agent": random.choice(UA_POOL),
    "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7"
}

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    context = browser.new_context(user_agent=random.choice(UA_POOL))
    page = context.new_page()
    try:
        print("Navigating to Amazon...")
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(3)
        html = page.content()
        print("Loaded HTML length:", len(html))
    except Exception as e:
        print("Playwright failed:", e)
        html = ""
    finally:
        browser.close()

if html:
    soup = BeautifulSoup(html, "html.parser")
    # Save a snippet of the page structure
    with open("scratch/amazon_snippet.html", "w", encoding="utf-8") as f:
        f.write(soup.prettify()[:50000])
        
    print("\n--- Diagnostic Findings ---")
    print("Does gridItemRoot exist?", len(soup.select("div#gridItemRoot")))
    print("Does zg-grid-general-faceout exist?", len(soup.select("div.zg-grid-general-faceout")))
    print("Does p13n-sc-unconstrained-browser exist?", len(soup.select(".p13n-sc-unconstrained-browser")))
    print("Does li.a-carousel-card exist?", len(soup.select("li.a-carousel-card")))
    print("Does div[data-component-type='s-search-result'] exist?", len(soup.select("div[data-component-type='s-search-result']")))
    
    # Try other elements
    print("All divs with ID containing grid:", len(soup.find_all("div", id=re.compile("grid"))))
    print("All divs with class containing faceout:", len(soup.find_all("div", class_=re.compile("faceout"))))
    
    # Print some details of the first grid items found
    faceouts = soup.select("div.zg-grid-general-faceout") or soup.select("div#gridItemRoot")
    if faceouts:
        print("\nFirst faceout snippet:")
        print(faceouts[0].prettify()[:1000])
    else:
        print("\nNo direct faceouts found. Finding any links wrapping images...")
        links_with_imgs = [a for a in soup.find_all("a") if a.find("img")]
        print("Found links with images:", len(links_with_imgs))
        if links_with_imgs:
            print("First link with image HTML:")
            print(links_with_imgs[0].prettify()[:800])
