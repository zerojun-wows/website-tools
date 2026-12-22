from dataclasses import dataclass


@dataclass
class UpdatePoint:
    title: str
    description: str
    start_date: str | None = None
    end_date: str | None = None
    comment: str = ""


@dataclass
class WowsUpdate:
    title: str
    update_number: str
    introduction: str
    release_date: str | None
    update_points: list[UpdatePoint]
    source_url: str
