import json
from dataclasses import asdict
from pathlib import Path

from website_tools.wows_updates.models import WowsUpdate


def save_update(update: WowsUpdate, filepath: str) -> None:
    """Speichert ein WoWS-Update einschließlich Kommentare als JSON."""

    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            asdict(update),
            file,
            ensure_ascii=False,
            indent=4,
        )

def load_update(filepath: str) -> WowsUpdate:
    """Lädt ein gespeichertes WoWS-Update einschließlich Kommentare."""

    path = Path(filepath)

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    from website_tools.wows_updates.models import UpdatePoint

    data["update_points"] = [
        UpdatePoint(**point)
        for point in data["update_points"]
    ]

    return WowsUpdate(**data)