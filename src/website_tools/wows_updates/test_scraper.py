
import requests

from website_tools.wows_updates.scraper import (
    fetch_page,
    parse_html,
)

URL = (
    "https://worldofwarships.eu/de/news/game-updates/"
    "update-1510-horror-from-the-abyss/"
)


def main():
    print("Lade Webseite ...")

    html = fetch_page(URL)

    for position in range(len(html)):
        if html.startswith("content-api", position):
            print(html[max(0, position - 150):position + 250])

    # print(f"HTTP-Status: {requests.get(URL, timeout=20).status_code}")

    # print(html[:1000])

    print(f"HTML geladen: {len(html)} Zeichen")

    print("Analysiere HTML ...")

    soup = parse_html(html)

    print(soup.get_text(" ", strip=True)[:2000])

    if soup.title:
        print(f"Seitentitel: {soup.title.get_text(strip=True)}")
    else:
        print("Kein Seitentitel gefunden.")



if __name__ == "__main__":
    main()
