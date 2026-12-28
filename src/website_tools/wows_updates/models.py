from dataclasses import dataclass


@dataclass
class UpdatePoint:
    """
    Represents a single point of an update in World of Warships.
    """

    title: str
    description: str
    start_date: str | None = None
    end_date: str | None = None
    comment: str = ""


@dataclass
class WowsUpdate:
    """
    Represents a World of Warships update with its details.
    """

    title: str
    update_number: str
    introduction: str
    release_date: str | None
    update_points: list[UpdatePoint]
    source_url: str
