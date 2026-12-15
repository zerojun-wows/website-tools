from pathlib import Path
from website_tools.wows_updates.llm_extractor import extract_update
from website_tools.wows_updates.scraper import scrape_update
from website_tools.wows_updates.storage import save_update, load_update

import streamlit as st

st.set_page_config(
    page_title="WoWS Update-Assistent",
    page_icon="⚓",
    layout="wide",
)

st.title("⚓ World of Warships - Update-Assistent")
st.write("Erstelle Beiträge für deine World-of-Warships-Webseite.")

st.subheader("Gespeicherte Updates")

update_files = sorted(Path("data/updates").glob("update_*.json"))

if update_files:
    selected_file = st.selectbox(
        "Gespeichertes Update auswählen",
        options=update_files,
        format_func=lambda path: path.stem.replace("update_", "").replace("_", "."),
    )
else:
    st.info("Noch keine gespeicherten Updates vorhanden.")

if update_files:
    if st.button("Gespeichertes Update laden"):
        try:
            update = load_update(str(selected_file))
            st.session_state["update"] = update

            st.write("DEBUG – neu analysiertes Update:", update.title)
            st.write("DEBUG – Session-State Titel:", st.session_state.get("update_title"))

            st.session_state["update_title"] = update.title
            st.session_state["update_number"] = update.update_number
            st.session_state["update_introduction"] = update.introduction
            st.session_state["update_release_date"] = update.release_date or ""

            for index, point in enumerate(update.update_points, start=1):
                st.session_state[f"point_comment_{index}"] = point.comment

            st.success("Gespeichertes Update wurde geladen.")

        except Exception as error:
            st.error(f"Fehler beim Laden: {error}")

update_url = st.text_input(
    "URL des offiziellen Updateartikels",
    placeholder="https://worldofwarships.eu/...",
)

if "update" not in st.session_state:
    st.session_state["update"] = None

    # Vorherige Analyse und Eingabewerte zurücksetzen
    # st.session_state["update"] = None

    # for key in [
    #     "update_title",
    #     "update_number",
    #     "update_introduction",
    #     "update_release_date",
    # ]:
        # st.session_state.pop(key, None)

    # Alte Kommentare entfernen
    # for key in list(st.session_state.keys()):
    #     if key.startswith("point_comment_"):
    #         del st.session_state[key]

if st.button("Update analysieren"):
    st.write("DEBUG – Button Update analysieren wurde ausgelöst")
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

            st.write("DEBUG – Analyse abgeschlossen:", update.title)

            st.session_state["update"] = update

            st.write("DEBUG – Session-State nach Zuweisung:", st.session_state.get("update_title"))

            st.success("Update erfolgreich analysiert!")

        except Exception as error:
            st.error(f"Fehler bei der Analyse: {error}")


if st.session_state["update"] is not None:
    update = st.session_state["update"]

    st.write("### Extrahierte Update-Daten")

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

    st.write(f"### Updatepunkte ({len(update.update_points)})")

    for index, point in enumerate(update.update_points, start=1):
        st.write(f"**{index}. {point.title}**")
        st.write(point.description)
        st.write(f"Zeitraum: {point.start_date} bis {point.end_date}")
        comment_key = f"point_comment_{index}"

        if comment_key not in st.session_state:
            st.session_state[comment_key] = point.comment

        point.comment = st.text_area(
            f"Mein Kommentar zu Punkt {index}",
            key=comment_key,
        )

        st.divider()

    if st.button("Update speichern"):
        try:
            filepath = (
                f"data/updates/update_{update.update_number.replace('.', '_')}.json"
            )
            save_update(update, filepath)
            st.success(f"Update wurde gespeichert: {filepath}")
        except Exception as error:
            st.error(f"Fehler beim Speichern: {error}")