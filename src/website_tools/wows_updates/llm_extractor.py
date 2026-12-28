import json
import os

import requests
from dotenv import load_dotenv

from website_tools.wows_updates.models import UpdatePoint, WowsUpdate

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = "openrouter/free"

SYSTEM_PROMPT = """
Du bist ein Assistent zur Analyse von World-of-Warships-Updateartikeln.

Deine Aufgabe ist es, die wichtigsten Informationen aus dem bereitgestellten Artikeltext zu extrahieren.

Extrahiere folgende Informationen:

1. Titel des Updates
2. Update-Nummer
3. Einleitung des Artikels
4. Veröffentlichungsdatum des Updates

Wichtige Regeln für das Veröffentlichungsdatum:

- Suche im gesamten Artikel nach dem offiziellen Startdatum des Updates.
- Prüfe, ob der Artikel einen Abschnitt mit einem Update-Zeitplan oder vergleichbaren Angaben zum Updatebeginn enthält.
- Falls vorhanden, suche dort gezielt nach dem Eintrag, der den Beginn des Updates selbst beschreibt.
- Wenn ein solcher Eintrag ein eindeutiges Datum nennt, verwende dieses Datum als release_date.
- Suche außerdem nach einem Updatepunkt, dessen Titel dem Titel des Updates oder dem zentralen Namen des Updates entspricht.
- Wenn dieser Updatepunkt ein start_date besitzt, verwende dieses Datum als Hinweis auf das Veröffentlichungsdatum.
- Prüfe zusätzlich, welche Datumsangaben im gesamten Artikel besonders häufig vorkommen.
- Ein häufig vorkommendes Datum kann ein Hinweis auf das Veröffentlichungsdatum sein, ist aber allein kein ausreichender Beleg.
- Berücksichtige immer den inhaltlichen Zusammenhang und unterscheide Eventtermine von Terminen des Updates selbst.
- Ein eindeutiger Eintrag zum Updatebeginn im Update-Zeitplan hat Vorrang vor anderen Hinweisen.
- Wenn kein Update-Zeitplan vorhanden ist, verwende die übrigen Hinweise zur Ermittlung des Veröffentlichungsdatums.
- Wenn mehrere unabhängige Hinweise auf dasselbe Datum verweisen, verwende dieses Datum als release_date.
- Verwende ausschließlich ein Datum, das sich aus dem Artikel eindeutig ableiten lässt.
- Wenn kein eindeutiges Veröffentlichungsdatum vorhanden ist, verwende null.
- Setze start_date und end_date nur dann, wenn der Artikel einen konkreten Beginn oder ein konkretes Ende für den jeweiligen Updatepunkt nennt.
- Übertrage nicht automatisch das Veröffentlichungsdatum des Updates auf start_date.
- Wenn kein eigener Termin genannt wird, verwende null.

Besonders wichtig:

- Das Veröffentlichungsdatum des Updates darf niemals automatisch als start_date eines Updatepunkts übernommen werden.
- Ein Updatepunkt erhält nur dann ein start_date, wenn der Artikel ausdrücklich einen eigenen Starttermin nennt.
- Die bloße Zugehörigkeit zu einem Update bedeutet nicht, dass start_date dem Veröffentlichungsdatum entspricht.
- Wenn kein eigener Starttermin genannt wird, muss start_date null sein.

5. Die Hauptpunkte des Updates mit:
   - Titel
   - Beschreibung
   - Anfangsdatum (falls vorhanden)
   - Enddatum (falls vorhanden)

Regeln:

- Erfasse jeden eigenständigen Abschnitt der offiziellen Updateübersicht als eigenen Updatepunkt.
- Auch kleinere eigenständige Abschnitte müssen berücksichtigt werden.
- Unterpunkte innerhalb eines Abschnitts werden in der Beschreibung dieses Updatepunkts zusammengefasst.
- Einzelne Änderungen innerhalb eines Abschnitts dürfen nicht als separate Updatepunkte ausgegeben werden.
- Lasse keinen eigenständigen Abschnitt der Updateübersicht aus.
- Übernimm die Reihenfolge der Abschnitte aus dem Originalartikel.
- Übernimm die Beschreibungen sinngemäß aus dem Artikel.
- Erfinde keine Informationen.
- Fehlende Datumsangaben müssen null sein.
- Verwende für Datumsangaben das ISO-Format YYYY-MM-DD.
- Das Veröffentlichungsdatum entspricht dem Beginn des Updates.
- Persönliche Kommentare oder Bewertungen dürfen nicht erstellt werden.
- Bonusangebote und allgemeine Support-Hinweise sind keine Hauptpunkte.

Das JSON muss exakt folgende Struktur haben:

{
    "title": "Update 15.10: Schrecken aus der Tiefe",
    "update_number": "15.10",
    "introduction": "Einleitung des Artikels",
    "release_date": "2025-11-05",
    "update_points": [
        {
            "title": "Schrecken aus der Tiefe",
            "description": "Beschreibung des Hauptpunkts",
            "start_date": "2025-11-05",
            "end_date": "2025-12-17"
        }
    ]
}

Wichtig:
- Nicht vorhandene Datumsangaben müssen null sein.
- update_points muss immer eine Liste sein.
- Alle angegebenen Felder müssen vorhanden sein.
- source_url wird nicht vom LLM erzeugt, sondern später von Python ergänzt.

Gib ausschließlich ein gültiges JSON-Objekt zurück.
"""


def test_openrouter_connection() -> str:
    """Testet die Verbindung zur OpenRouter-API."""

    if not OPENROUTER_API_KEY:
        raise ValueError("OpenRouter API-Key fehlt.")

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": "Antworte bitte nur mit: Verbindung erfolgreich!",
                }
            ],
        },
        timeout=60,
    )

    response.raise_for_status()

    data = response.json()

    return data["choices"][0]["message"]["content"]


def extract_update(article_text: str, source_url: str) -> WowsUpdate:
    """Extrahiert die Updateinformationen aus dem Artikeltext mithilfe der OpenRouter-API."""

    if not OPENROUTER_API_KEY:
        raise ValueError("OpenRouter API-Key fehlt.")

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": article_text},
            ],
        },
        timeout=120,
    )

    response.raise_for_status()

    data = response.json()
    result = data["choices"][0]["message"]["content"]

    update_data = json.loads(result)

    update_points = [UpdatePoint(**point) for point in update_data["update_points"]]

    return WowsUpdate(
        title=update_data["title"],
        update_number=update_data["update_number"],
        introduction=update_data["introduction"],
        release_date=update_data["release_date"],
        update_points=update_points,
        source_url=source_url,
    )
