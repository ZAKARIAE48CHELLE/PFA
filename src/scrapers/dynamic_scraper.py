import re
import sys
import json
import time
import random
import logging
from datetime import datetime
from bs4 import BeautifulSoup
import requests
from playwright.sync_api import sync_playwright

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
log = logging.getLogger("dynamic_scraper")

UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
]

TODAY = datetime.today().strftime("%Y-%m-%d")

def get_headers():
    return {
        "User-Agent": random.choice(UA_POOL),
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Cache-Control": "max-age=0",
        "Connection": "keep-alive"
    }

def clean_price(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text.replace("\u202f", " ").replace("\xa0", " ").strip())

def price_to_float(text: str) -> float | None:
    if not text:
        return None
    cleaned = re.sub(r"[^\d,\.]", "", clean_price(text)).replace(",", ".")
    parts = cleaned.split(".")
    if len(parts) > 2:
        cleaned = "".join(parts[:-1]) + "." + parts[-1]
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None

def build_offer_block(price_initial, price_offre, currency="MAD"):
    if price_initial and price_offre and price_initial > price_offre:
        pct = round((price_initial - price_offre) / price_initial * 100, 2)
        if pct >= 0.1:
            return [{
                "typeOffre": "pourcentage",
                "valeurOffre": pct,
                "monnaie": currency,
                "dateCreation": TODAY,
                "statut": "active"
            }]
    return []

# --- PLATFORM SCRAPERS ---

def scrape_jumia(url: str, limit: int = 50) -> list:
    log.info(f"Scraping Jumia: {url} (limit: {limit})")
    headers = get_headers()
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        html = resp.text
    except Exception as e:
        log.warning(f"Jumia requests failed: {e}. Falling back to Playwright...")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page(extra_http_headers=headers)
            page.goto(url, wait_until="networkidle", timeout=60000)
            html = page.content()
            browser.close()

    soup = BeautifulSoup(html, "html.parser")
    articles = soup.select("article.prd")
    results = []

    for art in articles[:limit]:
        try:
            a_tag = art.select_one("a.core")
            if not a_tag or not a_tag.get("href"):
                continue
            href = a_tag["href"]
            link = href if href.startswith("http") else f"https://www.jumia.ma{href}"

            title_el = art.select_one("h3.name") or art.select_one(".name")
            title = title_el.get_text(strip=True) if title_el else ""
            if not title:
                continue

            price_offer_el = art.select_one("div.prc")
            price_new_str = price_offer_el.get_text() if price_offer_el else ""
            price_old_el = art.select_one("div.old")
            price_old_str = price_old_el.get_text() if price_old_el else ""

            prix_offre = price_to_float(price_new_str)
            prix_initial = price_to_float(price_old_str)
            prix_base = prix_offre if prix_offre else prix_initial

            seller_el = art.select_one(".aut") or art.select_one(".shps")
            seller = seller_el.get_text(strip=True) if seller_el else "Jumia Vendor"

            loc_el = art.select_one(".loc")
            location = loc_el.get_text(strip=True) if loc_el else "Maroc"

            img_el = art.select_one("img.img")
            image = ""
            if img_el:
                image = img_el.get("data-src") or img_el.get("src") or ""

            rating_el = art.select_one(".stars._s")
            rating = ""
            if rating_el:
                style = rating_el.get("style", "")
                m = re.search(r"width:\s*(\d+(?:\.\d+)?)", style)
                if m:
                    rating = str(round(float(m.group(1)) / 100 * 5, 2))

            results.append({
                "titre": title,
                "prixInitial": prix_initial,
                "prixBase": prix_base,
                "prixOffre": prix_offre,
                "categorie": "Smartphones" if "phone" in url.lower() or "smart" in url.lower() else "Informatique",
                "location": location,
                "statut": "actif",
                "monnaie": "MAD",
                "offre": build_offer_block(prix_initial, prix_offre, "MAD"),
                "seller": seller,
                "rating": rating,
                "image": image,
                "link": link,
                "date": TODAY,
                "source": "Jumia"
            })
        except Exception as e:
            log.debug(f"Jumia card parse error: {e}")

    return results

def scrape_electroplanet(url: str, limit: int = 50) -> list:
    log.info(f"Scraping Electroplanet: {url} (limit: {limit})")
    results = []
    
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1920, "height": 1080}, user_agent=random.choice(UA_POOL))
        page = context.new_page()
        
        try:
            # Append product list limit to force Magento to load a full page
            sep = "&" if "?" in url else "?"
            full_url = f"{url}{sep}product_list_limit=all"
            page.goto(full_url, wait_until="domcontentloaded", timeout=60000)
            
            # Simple soft scroll to trigger lazy loading images/grids
            for i in range(5):
                page.evaluate(f"window.scrollTo(0, {i * 1200})")
                time.sleep(0.5)
            
            html = page.content()
        except Exception as e:
            log.error(f"Electroplanet navigation error: {e}")
            html = ""
        finally:
            browser.close()
            
    if not html:
        return results

    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select("li.item.product.product-item")
    seen_links = set()

    for card in cards[:limit]:
        try:
            a_tag = card.select_one("a.product-item-link")
            if not a_tag or not a_tag.get("href"):
                continue
            link = a_tag["href"]
            if link in seen_links:
                continue
            seen_links.add(link)

            spans = a_tag.find_all("span")
            title = " ".join([s.get_text(strip=True) for s in spans]) if spans else a_tag.get_text(strip=True)
            if not title:
                continue

            price_offer_el = card.select_one(".special-price .price") or card.select_one(".price-wrapper .price")
            price_old_el = card.select_one(".old-price .price")
            
            prix_offre = price_to_float(price_offer_el.get_text()) if price_offer_el else None
            prix_initial = price_to_float(price_old_el.get_text()) if price_old_el else None
            
            if prix_initial is None:
                prix_initial = prix_offre
            prix_base = prix_offre if prix_offre is not None else prix_initial
            brand = spans[0].get_text(strip=True) if spans else "Electroplanet"

            img_el = card.select_one("img.product-image-photo")
            image = img_el.get("src") if img_el else ""

            results.append({
                "titre": title,
                "prixInitial": prix_initial,
                "prixBase": prix_base,
                "prixOffre": prix_offre,
                "categorie": "Électroménager" if "electromenager" in url.lower() else "Informatique",
                "location": "Electroplanet.ma",
                "statut": "actif",
                "monnaie": "MAD",
                "offre": build_offer_block(prix_initial, prix_offre, "MAD"),
                "seller": brand,
                "rating": "4.0",
                "image": image,
                "link": link,
                "date": TODAY,
                "source": "Electroplanet"
            })
        except Exception as e:
            log.debug(f"Electroplanet card parse error: {e}")

    return results

def scrape_steam(url: str, limit: int = 50) -> list:
    log.info(f"Scraping Steam: {url} (limit: {limit})")
    results = []
    headers = get_headers()
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        html = resp.text
    except Exception as e:
        log.error(f"Steam requests error: {e}")
        return results

    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("#search_resultsRows a.search_result_row")
    if not rows:
        # Fallback in case search is inside standard body listing
        rows = soup.select("a.search_result_row")

    for row in rows[:limit]:
        try:
            title_el = row.select_one("span.title")
            titre = title_el.get_text(strip=True) if title_el else ""
            if not titre:
                continue

            link = row.get("href", "").split("?")[0]
            image_el = row.select_one(".search_capsule img")
            image_url = image_el.get("src") if image_el else ""

            orig_el = row.select_one(".discount_original_price")
            prix_initial = price_to_float(orig_el.get_text(strip=True)) if orig_el else None

            final_el = row.select_one(".discount_final_price")
            prix_offre = price_to_float(final_el.get_text(strip=True)) if final_el else None

            if prix_offre is None:
                price_block = row.select_one(".search_price")
                if price_block:
                    prix_offre = price_to_float(price_block.get_text(strip=True))

            if prix_initial is None:
                prix_initial = prix_offre
            prix_base = prix_offre if prix_offre is not None else prix_initial

            rating_el = row.select_one(".search_review_summary")
            rating_text = rating_el.get("data-tooltip-html", "") if rating_el else ""
            rating = ""
            if rating_text:
                rating_clean = BeautifulSoup(rating_text, "html.parser").get_text(strip=True)
                m = re.search(r"(\d+)\s*%", rating_clean)
                if m:
                    rating = str(round(float(m.group(1)) / 100 * 5, 2))

            results.append({
                "titre": titre,
                "prixInitial": prix_initial,
                "prixBase": prix_base,
                "prixOffre": prix_offre,
                "categorie": "Gaming",
                "location": "Steam",
                "statut": "actif",
                "monnaie": "EUR",
                "offre": build_offer_block(prix_initial, prix_offre, "EUR"),
                "seller": "Valve",
                "rating": rating,
                "image": image_url,
                "link": link,
                "date": TODAY,
                "source": "Steam"
            })
        except Exception as e:
            log.debug(f"Steam item parse error: {e}")

    return results

def scrape_avito(url: str, limit: int = 50) -> list:
    log.info(f"Scraping Avito: {url} (limit: {limit})")
    results = []
    
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(user_agent=random.choice(UA_POOL))
        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(3)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(1)
            html = page.content()
        except Exception as e:
            log.error(f"Avito navigation failed: {e}")
            html = ""
        finally:
            browser.close()

    if not html:
        return results

    soup = BeautifulSoup(html, "html.parser")
    # Avito cards are links starting with sc-1jge648-0
    cards = soup.select("a.sc-1jge648-0") or soup.select("a[href*='/fr/']")
    seen_links = set()

    for card in cards[:limit]:
        try:
            link = card.get("href", "")
            if not link:
                continue
            if not link.startswith("http"):
                link = f"https://www.avito.ma{link}"
            if link in seen_links:
                continue
            seen_links.add(link)

            title_el = card.select_one("p.sc-1x0vz2r-0.iHApav") or card.select_one("p[class*='title']")
            title = title_el.get_text(strip=True) if title_el else ""
            if not title:
                continue

            price_el = card.select_one("span.sc-3286ebc5-2") or card.select_one("span[class*='Price']")
            price_old_el = card.select_one("span.sc-3286ebc5-3")
            
            prix_offre = price_to_float(price_el.get_text()) if price_el else None
            prix_initial = price_to_float(price_old_el.get_text()) if price_old_el else None
            
            if prix_initial is None:
                prix_initial = prix_offre
            prix_base = prix_offre if prix_offre is not None else prix_initial

            location_el = card.select_one("p.sc-1x0vz2r-0.layWaX") or card.select_one("p[class*='Location']")
            location = location_el.get_text(strip=True) if location_el else "Maroc"

            seller_el = card.select_one("p.sc-1x0vz2r-0.hNCqYw")
            seller = seller_el.get_text(strip=True) if seller_el else "Avito User"

            img_el = card.select_one("img")
            image = img_el.get("src") if img_el else ""

            results.append({
                "titre": title,
                "prixInitial": prix_initial,
                "prixBase": prix_base,
                "prixOffre": prix_offre,
                "categorie": "Informatique" if "informatique" in url.lower() else "Maison",
                "location": location,
                "statut": "actif",
                "monnaie": "MAD",
                "offre": build_offer_block(prix_initial, prix_offre, "MAD"),
                "seller": seller,
                "rating": "",
                "image": image,
                "link": link,
                "date": TODAY,
                "source": "Avito"
            })
        except Exception as e:
            log.debug(f"Avito card parse error: {e}")

    return results

def scrape_amazon(url: str, limit: int = 50) -> list:
    log.info(f"Scraping Amazon: {url} (limit: {limit})")
    results = []
    
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(user_agent=random.choice(UA_POOL))
        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(2)
            html = page.content()
        except Exception as e:
            log.error(f"Amazon navigation failed: {e}")
            html = ""
        finally:
            browser.close()

    if not html:
        return results

    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select("div[data-component-type='s-search-result']")
    is_landing_page = False
    
    if not cards:
        cards = soup.select("li.a-carousel-card")
        if cards:
            is_landing_page = True
            
    seen_links = set()

    for card in cards[:limit]:
        try:
            if is_landing_page:
                a_tag = card.select_one("a.a-link-normal")
                if not a_tag or not a_tag.get("href"):
                    continue
                href = a_tag["href"]
                link = href if href.startswith("http") else f"https://www.amazon.fr{href}"
                if link in seen_links:
                    continue
                seen_links.add(link)

                title_el = card.select_one(".p13n-sc-truncate") or card.select_one("div.p13n-sc-truncate-desktop-type2") or card.select_one("a.a-link-normal span")
                title = title_el.get_text(strip=True) if title_el else ""
                if not title:
                    continue

                price_el = card.select_one(".a-price") or card.select_one("span.a-color-price") or card.select_one("[class*='p13n-sc-price']")
                prix_offre = None
                if price_el:
                    price_whole = price_el.select_one(".a-price-whole")
                    price_frac = price_el.select_one(".a-price-fraction")
                    if price_whole:
                        frac = price_frac.get_text(strip=True) if price_frac else "00"
                        prix_offre = price_to_float(f"{price_whole.get_text(strip=True)}.{frac}")
                    else:
                        prix_offre = price_to_float(price_el.get_text())

                old_price_el = card.select_one(".a-text-price span.a-offscreen") or card.select_one(".basisPrice .a-offscreen") or card.select_one("[class*='basis-price'] .a-offscreen")
                prix_initial = price_to_float(old_price_el.get_text()) if old_price_el else None

                if prix_initial is None:
                    prix_initial = prix_offre
                prix_base = prix_offre if prix_offre is not None else prix_initial

                rating_el = card.select_one(".a-icon-alt")
                rating = ""
                if rating_el:
                    m = re.search(r"(\d+(?:[\.,]\d+)?)", rating_el.get_text())
                    if m:
                        rating = m.group(1).replace(",", ".")

                img_el = card.select_one("img.p13n-product-image") or card.select_one("img")
                image = img_el.get("src") if img_el else ""
            else:
                a_tag = card.select_one("h2 a.a-link-normal")
                if not a_tag or not a_tag.get("href"):
                    continue
                href = a_tag["href"]
                link = href if href.startswith("http") else f"https://www.amazon.fr{href}"
                if link in seen_links:
                    continue
                seen_links.add(link)

                title_el = card.select_one("h2 a.a-link-normal span")
                title = title_el.get_text(strip=True) if title_el else ""
                if not title:
                    continue

                price_whole = card.select_one(".a-price-whole")
                price_frac = card.select_one(".a-price-fraction")
                prix_offre = None
                if price_whole:
                    frac = price_frac.get_text(strip=True) if price_frac else "00"
                    prix_offre = price_to_float(f"{price_whole.get_text(strip=True)}.{frac}")

                old_price_el = card.select_one(".a-text-price span.a-offscreen") or card.select_one(".basisPrice .a-offscreen")
                prix_initial = price_to_float(old_price_el.get_text()) if old_price_el else None

                if prix_initial is None:
                    prix_initial = prix_offre
                prix_base = prix_offre if prix_offre is not None else prix_initial

                rating_el = card.select_one("i.a-icon-star span.a-icon-alt")
                rating = ""
                if rating_el:
                    m = re.search(r"(\d+(?:[\.,]\d+)?)", rating_el.get_text())
                    if m:
                        rating = m.group(1).replace(",", ".")

                img_el = card.select_one("img.s-image")
                image = img_el.get("src") if img_el else ""

            results.append({
                "titre": title,
                "prixInitial": prix_initial,
                "prixBase": prix_base,
                "prixOffre": prix_offre,
                "categorie": "Informatique",
                "location": "Amazon",
                "statut": "actif",
                "monnaie": "EUR",
                "offre": build_offer_block(prix_initial, prix_offre, "EUR"),
                "seller": "Amazon Seller",
                "rating": rating,
                "image": image,
                "link": link,
                "date": TODAY,
                "source": "Amazon"
            })
        except Exception as e:
            log.debug(f"Amazon card parse error: {e}")

    return results

# --- MAIN DISPATCHER ---

def scrape_dynamic_url(url: str, limit: int = 50) -> tuple[str, list]:
    """
    Detect platform and run appropriate scraper.
    Returns: (source_name, products_list)
    """
    url_lower = url.lower()
    
    if "jumia.ma" in url_lower or "jumia.com" in url_lower:
        return "Jumia", scrape_jumia(url, limit)
    elif "electroplanet.ma" in url_lower:
        return "Electroplanet", scrape_electroplanet(url, limit)
    elif "steampowered.com" in url_lower or "steam" in url_lower:
        return "Steam", scrape_steam(url, limit)
    elif "avito.ma" in url_lower:
        return "Avito", scrape_avito(url, limit)
    elif "amazon.fr" in url_lower or "amazon.com" in url_lower or "amazon." in url_lower:
        return "Amazon", scrape_amazon(url, limit)
    else:
        log.warning(f"Unknown website domain for URL: {url}. Falling back to Jumia crawler...")
        return "Unknown", scrape_jumia(url, limit)

if __name__ == "__main__":
    test_url = "https://www.jumia.ma/phones-tablets--smartphones/"
    src, results = scrape_dynamic_url(test_url, limit=5)
    print(f"Scraped {len(results)} items from {src}:")
    print(json.dumps(results[:2], ensure_ascii=False, indent=2))
