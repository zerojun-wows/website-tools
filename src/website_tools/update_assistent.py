import json
from datetime import datetime
from pathlib import Path

import streamlit as st

from website_tools.wows_updates.llm_extractor import extract_update
from website_tools.wows_updates.scraper import scrape_update
from website_tools.wows_updates.storage import load_update, save_update

# ─── functions for this page ────────────────────────────────────────


def format_date(date_value: str | None) -> str:
    if not date_value:
        return ""

    try:
        return datetime.strptime(date_value, "%Y-%m-%d").strftime("%d.%m.%Y")
    except ValueError:
        return date_value


def format_date_range(start_date: str | None, end_date: str | None) -> str:
    if start_date and end_date:
        return f" ({format_date(start_date)} bis {format_date(end_date)})"
    elif start_date:
        return f" (ab {format_date(start_date)})"
    elif end_date:
        return f" (bis {format_date(end_date)})"

    return ""


def format_date_range_for_flatpress(
    start_date: str | None, end_date: str | None
) -> str:
    date_range = format_date_range(start_date, end_date).strip()

    return f" <small>{date_range}</small>" if date_range else ""


def generate_flatpress_post(update) -> str:
    lines = [
        # Einleitung
        update.introduction,
        "",
        # Übersicht
        "[b]Übersicht der im Update enthaltenen Punkte:[/b]",
        "[list=#]",
    ]

    for point in update.update_points:
        date_range = format_date_range_for_flatpress(
            point.start_date,
            point.end_date,
        )
        lines.append(f"[*] {point.title}{date_range}")

    lines.extend(
        [
            "[/list]",
            "",
            # Besprechung
            "[b]Besprechung der Punkte[/b] [more]",
            "",
        ]
    )

    for index, point in enumerate(update.update_points, start=1):
        date_range = format_date_range_for_flatpress(
            point.start_date,
            point.end_date,
        )
        lines.extend(
            [
                f"[b]{index}. {point.title}{date_range}[/b]",
                "",
                point.comment,
                "",
            ]
        )

    lines.extend(
        [
            # Quellenangaben
            "&nbsp;<br>[h6]Quellenangaben:[/h6]",
            "[list]",
            f'[*] <a href="{update.source_url}" target="_blank">{update.source_url}</a>',
            "[/list]",
        ]
    )
    return "\n".join(lines)


# ─── page content ───────────────────────────────────────────────────

st.set_page_config(
    page_title="WoWS Update-Assistent",
    page_icon="⚓",
    layout="wide",
)

st.title("⚓ WoWs - Update-Assistent")
st.write("Erstelle Beiträge für deine World-of-Warships-Webseite.")

# ─── 1. start new update article ────────────────────────────────────
with st.container(border=True):
    st.subheader("1. Neuen Updateartikel analysieren")

    update_url = st.text_input(
        "URL des offiziellen Updateartikels",
        placeholder="https://worldofwarships.eu/...",
    )

    if "update" not in st.session_state:
        st.session_state["update"] = None

    if st.button("Update analysieren"):
        # Alte Widget-Werte zurücksetzen
        for key in [
            "update_title",
            "update_number",
            "update_introduction",
            "update_release_date",
        ]:
            st.session_state.pop(key, None)

        # Alte Kommentare zurücksetzen
        for key in list(st.session_state.keys()):
            if key.startswith("point_comment_"):
                del st.session_state[key]

        st.session_state["update"] = None

        if not update_url.strip():
            st.warning("Bitte gib zuerst eine Artikel-URL ein.")
        else:
            try:
                with st.spinner("Lade Updateartikel ..."):
                    article_text = scrape_update(update_url)

                st.success("Artikel erfolgreich geladen!")

                with st.spinner("KI analysiert den Updateartikel ..."):
                    update = extract_update(article_text, update_url)

                st.session_state["update"] = update

                st.success("Update erfolgreich analysiert!")

            except (
                FileNotFoundError,
                json.JSONDecodeError,
                KeyError,
                TypeError,
            ) as error:
                st.error(f"Fehler beim Analysieren: {error}")

# ─── 2. load saved update article date ──────────────────────────────
with st.container(border=True):
    st.subheader("2. Gespeicherte Updates")

    update_files = sorted(Path("data/updates").glob("update_*.json"))

    if update_files:
        selected_file = st.selectbox(
            "Update auswählen",
            options=update_files,
            format_func=lambda path: path.stem.replace("update_", "").replace("_", "."),
        )
    else:
        st.info("Noch keine gespeicherten Updates vorhanden.")

    if update_files and st.button("Update laden"):
        try:
            update = load_update(str(selected_file))
            st.session_state["update"] = update

            st.session_state["update_title"] = update.title
            st.session_state["update_number"] = update.update_number
            st.session_state["update_introduction"] = update.introduction
            st.session_state["update_release_date"] = update.release_date or ""

            for index, point in enumerate(update.update_points, start=1):
                st.session_state[f"point_comment_{index}"] = point.comment

            st.success("Gespeichertes Update wurde geladen.")

        except (FileNotFoundError, json.JSONDecodeError, KeyError, TypeError) as error:
            st.error(f"Fehler beim Laden: {error}")


# ─── 3. Update data ─────────────────────────────────────────────────
if st.session_state["update"] is not None:
    update = st.session_state["update"]

    # ─── 3.1 Update header data ─────────────────────────────────────
    with st.container(border=True):
        st.subheader("3.1 Extrahierte Update-Daten")

        if "update_title" not in st.session_state:
            st.session_state["update_title"] = update.title

        update.title = st.text_input(
            "Titel des Updates",
            key="update_title",
        )

        if "update_number" not in st.session_state:
            st.session_state["update_number"] = update.update_number

        update.update_number = st.text_input(
            "Update-Nummer",
            key="update_number",
        )

        if "update_release_date" not in st.session_state:
            st.session_state["update_release_date"] = update.release_date or ""

        update.release_date = st.text_input(
            "Veröffentlichungsdatum (YYYY-MM-DD)",
            key="update_release_date",
        )

        if "update_introduction" not in st.session_state:
            st.session_state["update_introduction"] = update.introduction

        update.introduction = st.text_area(
            "Einleitung",
            height=150,
            key="update_introduction",
        )
    # ─── 3.2 Update points ──────────────────────────────────────────
    with st.container(border=True):
        st.subheader(f"3.2 Updatepunkte ({len(update.update_points)})")

        for index, point in enumerate(update.update_points, start=1):
            with st.container(border=True):
                point.title = st.text_input(
                    f"**{index}. {point.title}** <small>- Korrigieren, falls erforderlich</small>",
                    value=point.title,
                    key=f"point_title_{index}",
                )

                if date_range := (
                    format_date_range(point.start_date, point.end_date)
                    .replace("(", "")
                    .replace(")", "")
                ):
                    st.write(f"Zeitraum:{date_range}")
                else:
                    st.write("Zeitraum: Nicht angegeben")

                st.write(point.description)
                comment_key = f"point_comment_{index}"

                if comment_key not in st.session_state:
                    st.session_state[comment_key] = point.comment

                point.comment = st.text_area(
                    f"Mein Kommentar zu Punkt {index}",
                    key=comment_key,
                )

    # ─── 4. Save update data as json to be loadable later ───────────────
    with st.container(border=True):
        st.subheader("4. Update speichern")

        if st.button("Update speichern"):
            try:
                filepath = (
                    f"data/updates/update_{update.update_number.replace('.', '_')}.json"
                )
                save_update(update, filepath)
                st.success(f"Update wurde gespeichert: {filepath}")

            except (
                FileNotFoundError,
                json.JSONDecodeError,
                KeyError,
                TypeError,
            ) as error:
                st.error(f"Fehler beim Speichern: {error}")

# ─── 5. Flatpress output ───────────────────────────────────────────────
if st.session_state["update"] is not None:
    update = st.session_state["update"]

    with st.container(border=True):
        st.subheader("5. Flatpress-Artikel")

        st.write("Titel:")
        st.code(st.session_state["update_title"], language=None)

        st.write("Datum:")
        st.code(st.session_state["update_release_date"], language=None)

        st.write("Uhrzeit")
        st.code("19:00:00", language=None)

        flatpress_post = generate_flatpress_post(update)

        st.write("FlatPress-Beitrag (BBCode)")
        st.code(flatpress_post, language=None)

        st.download_button(
            label="Beitrag als TXT herunterladen",
            data=flatpress_post,
            file_name=f"{update.release_date}_{update.title.replace(':', '_').replace('.', '-').lower().replace(' ', '_')}.txt",
            mime="text/plain",
        )
