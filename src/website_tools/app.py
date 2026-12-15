from datetime import datetime
from pathlib import Path
from website_tools.wows_updates.llm_extractor import extract_update
from website_tools.wows_updates.scraper import scrape_update
from website_tools.wows_updates.storage import save_update, load_update

import streamlit as st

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

def generate_flatpress_post(update) -> str:
    lines = []

    # Einleitung
    lines.append(update.introduction)
    lines.append("")

    # Übersicht
    lines.append("[b]Übersicht der im Update enthaltenen Punkte:[/b]")
    lines.append("[list=#]")

    for point in update.update_points:
        date_range = format_date_range(
            point.start_date,
            point.end_date,
        )
        lines.append(f"[*] {point.title}{date_range}")

    lines.append("[/list]")
    lines.append("")

    # Besprechung
    lines.append("[b]Besprechung der Punkte[/b] [more]")
    lines.append("")

    for index, point in enumerate(update.update_points, start=1):
        date_range = format_date_range(
            point.start_date,
            point.end_date,
        )

        lines.append(f"[b]{index}. {point.title}{date_range}[/b]")
        lines.append("")
        lines.append(point.comment)
        lines.append("")

    # Quellenangaben
    lines.append("&nbsp;<br>[h6]Quellenangaben:[/h6]")
    lines.append("[list]")
    lines.append(
        f'[*] <a href="{update.source_url}" target="_blank">'
        f'{update.source_url}</a>'
    )
    lines.append("[/list]")

    return "\n".join(lines)

# ─── page content ───────────────────────────────────────────────────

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

st.divider()

# st.subheader("Beitragsvorschau")

flatpress_post = generate_flatpress_post(update)

st.subheader("FlatPress-Beitrag (BBCode)")
# st.text_area(
#     "Beitrag zum Kopieren",
#     value=flatpress_post,
#     height=600,
# )
st.code(flatpress_post, language=None)
# if st.session_state["update"] is not None:
#     update = st.session_state["update"]

#     st.markdown(f"# {update.title}")

#     st.markdown(update.introduction)

#     st.markdown(
#         "**Übersicht der im Update enthaltenen Punkte:**"
#     )

#     overview_items = []

#     for point in update.update_points:
#         date_range = format_date_range(point.start_date, point.end_date)

#         overview_items.append(f"[*] {point.title}{date_range}")

#     overview = "\n".join(overview_items)

#     st.text(f"[list=#]\n{overview}\n[/list]")

#     st.markdown("**Besprechung der Punkte**")
#     st.text("[more]")

#     for index, point in enumerate(update.update_points, start=1):
#         date_range = format_date_range(point.start_date, point.end_date)

#         st.text(f"[b]{index}. {point.title}{date_range}[/b]")
#         st.text(point.comment)
#         st.text("")

#     st.text("")
#     st.text("&nbsp;<br>[h6]Quellenangaben:[/h6]")
#     st.text("[list]")
#     st.text(
#         f'[*] <a href="{update.source_url}" target="_blank">'
#         f'{update.source_url}</a>'
#     )
#     st.text("[/list]")