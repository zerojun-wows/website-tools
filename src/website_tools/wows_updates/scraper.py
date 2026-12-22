from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

# import requests


# def fetch_page(url: str) -> str:
#     """Lädt eine Webseite und gibt den HTML-Inhalt zurück."""

#     response = requests.get(url, timeout=20)
#     response.raise_for_status()

#     return response.text


def parse_html(html: str) -> BeautifulSoup:
    """Wandelt HTML in ein durchsuchbares BeautifulSoup-Objekt um."""

    return BeautifulSoup(html, "lxml")


def get_article(soup):
    """Sucht den eigentlichen Updateartikel."""
    return soup.find("div", class_="content-custom")


def extract_article_text(article):
    """Extrahiert den vollständigen Text des Updateartikels."""

    if article is None:
        raise ValueError("Artikelcontainer wurde nicht gefunden.")

    return article.get_text("\n", strip=True)


def fetch_page_with_browser(url: str) -> str:
    """Lädt eine Webseite mit einem JavaScript-fähigen Browser."""

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        try:
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_selector("div.content-custom", timeout=15000)

            html = page.content()

        finally:
            browser.close()

    return html


def scrape_update(url: str) -> str:
    """Lädt einen WoWS-Updateartikel und extrahiert dessen Text."""

    html = fetch_page_with_browser(url)
    soup = parse_html(html)
    article = get_article(soup)
    article_text = extract_article_text(article)

    return article_text
