from website_tools.wows_updates.llm_extractor import extract_update
from website_tools.wows_updates.scraper import (
    fetch_page_with_browser,
    get_article,
    parse_html,
    scrape_update,
)

URL = (
    "https://worldofwarships.eu/de/news/game-updates/update-1510-horror-from-the-abyss/"
)
# URL = (
#     "https://worldofwarships.eu/de/news/game-updates/"
#     "update-159-pacific-front/"
# )


def test_article_structure():

    html = fetch_page_with_browser(URL)
    soup = parse_html(html)
    article = get_article(soup)

    print("\nHTML-Struktur des Artikels:")

    for tag in ["h1", "h2", "h3", "p", "ul", "ol", "li", "div"]:
        elements = article.find_all(tag)
        print(f"{tag}: {len(elements)}")

    print("\nÜberschriften des Artikels:")

    for heading in article.find_all(["h1", "h2", "h3"]):
        text = heading.get_text(" ", strip=True)
        if text:
            print(f"{heading.name}: {text}")


def first_three_sections():

    html = fetch_page_with_browser(URL)
    soup = parse_html(html)
    article = get_article(soup)

    print("\nErste drei Hauptabschnitte:")

    sections = article.find_all("h2")

    for heading in sections[:3]:
        print(f"\n## {heading.get_text(' ', strip=True)}")

        for element in heading.find_next_siblings():
            if element.name == "h2":
                break

            if element.name in ["h3", "p", "ul"]:
                print(f"{element.name}: {element.get_text(' ', strip=True)[:200]}")

    print("\nUntersuchung der Überschrift:")

    # heading = article.find(
    #     lambda tag: tag.name == "h2"
    #     and tag.get_text(" ", strip=True) == "Schrecken aus der Tiefe"
    # )

    heading = article.find(
        lambda tag: (
            tag.name == "h2"
            and tag.get_text(" ", strip=True).replace("\xa0", " ")
            == "Schrecken aus der Tiefe"
        )
    )

    print("\nÜberschriften mit tatsächlichem Textinhalt:")

    for heading in article.find_all("h2"):
        text = heading.get_text(" ", strip=True)
        print(repr(text))


def main():
    print("Lade WoWS-Updateartikel ...")

    article_text = scrape_update(URL)

    # print("\nArtikel erfolgreich extrahiert!")
    # print("Zeichen:", len(article_text))

    # print("\nAnfang des Artikels:")
    # print(article_text[:1000])

    # print("\nEnde des Artikels:")
    # print(article_text[-1000:])

    print("\nArtikel erfolgreich extrahiert!")
    print("Zeichen:", len(article_text))

    print("\nAnfang des Artikels:")
    print(article_text[:500])

    print("\nStarte LLM-Extraktion ...")
    result = extract_update(article_text, URL)

    print("\nLLM-Extraktion erfolgreich!")
    print("Datentyp:", type(result).__name__)
    print("Titel:", result.title)
    print("Update-Nummer:", result.update_number)
    print("Veröffentlichungsdatum:", result.release_date)
    print("Anzahl Updatepunkte:", len(result.update_points))
    print("Quellen-URL:", result.source_url)

    print("\nErkannte Updatepunkte:")

    for index, point in enumerate(result.update_points, start=1):
        print(f"\n{index}. {point.title}")
        print(f"   Beschreibung: {point.description}")
        print(f"   Beginn: {point.start_date}")
        print(f"   Ende: {point.end_date}")

    # test_article_structure()
    # first_three_sections()


if __name__ == "__main__":
    main()
