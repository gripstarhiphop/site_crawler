import csv
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
OUTPUT_FILE = "all_books.csv"
DEEP_SCRAPE = True
MAX_PAGES = None
HEADLESS = True

def build_driver():
    options = Options()
    if HEADLESS:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    service = Service(ChromeDriverManager(driver_version="150.0.7871.187").install())
    return webdriver.Chrome(service=service, options=options)

# Pull title, price, stock, link for every book on the current listing page.
def scrapelistingpage(driver):
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "article.product_pod")))

    books = []
    cards = driver.find_elements(By.CSS_SELECTOR, "article.product_pod")
    for card in cards:
        title = card.find_element(By.CSS_SELECTOR, "h3 a").get_attribute("title")
        price = card.find_element(By.CSS_SELECTOR, "p.price_color").text.strip()
        stock = card.find_element(By.CSS_SELECTOR, "p.instock.availability").text.strip()
        link = card.find_element(By.CSS_SELECTOR, "h3 a").get_attribute("href")
        books.append({"title":title, "price": price, "stock": stock, "url": link})

    return books

# Visit an individual product page to get the exact stock count. Only used in deep mode.
def scrapeproductdetail(driver, url):
    driver.get(url)
    wait = WebDriverWait(driver, 10)
    try:
        stock_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "p.instock.availability")))
        return stock_el.text.strip()
    except (TimeoutException, NoSuchElementException):
        return "UNKNOWN"

def hasnextpage(driver):
    try:
        driver.find_element(By.CSS_SELECTOR, "li.next a")
        return True
    except NoSuchElementException:
        return False

def gonextpage(driver):
    nextlink = driver.find_element(By.CSS_SELECTOR, "li.next a")
    nextlink.click()

def crawlsite():
    driver = build_driver()
    all_books = []
    pagecount = 0
    try:
        driver.get(START_URL)
        while True:
            pagecount += 1
            print(f"Scraping listing page {pagecount}")
            books = scrapelistingpage(driver)
            all_books.extend(books)

            if MAX_PAGES is not None and pagecount >= MAX_PAGES:
                break
            if not hasnextpage(driver):
                break
            gonextpage(driver)

        if DEEP_SCRAPE:
            print(f"Deep scrape enabled - visiting {len(all_books)} product pages for exact stock")
            for i, book in enumerate(all_books, start=1):
                book["exact_stock"] = scrapeproductdetail(driver, book["url"])
                if i % 25 == 0:
                    print(f"  {i}/{len(all_books)} product pages done")

    finally:
        driver.quit()

    return all_books

def savecsv(books):
    if not books:
        print("No books collected = nothing to save")
        return
    fieldnames = list(books[0].keys())
    with open(OUTPUT_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(books)

    print(f"Saved {len(books)} books to {OUTPUT_FILE}")


if __name__ == "__main__":
    start_time = datetime.now()
    books = crawlsite()
    savecsv(books)
    elapsed = (datetime.now() - start_time).total_seconds()
    print(f"Done in {elapsed:.1f} seconds. Total books: {len(books)}")
