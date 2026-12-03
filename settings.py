from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Level:
    name: str
    accent: tuple[int, int, int]
    code: str
    clue: str
    description: str


LEVELS = (
    Level(
        name="Die Kristallkammer",
        accent=(80, 205, 230),
        code="371",
        clue="Drei Kristalle tragen Zahlen: Blau die 3, Rot die 7, Gold die 1. "
        "Lies die Farben in dieser Reihenfolge.",
        description="Finde den Hinweis und öffne das Zahlenschloss.",
    ),
    Level(
        name="Der vergessene Irrgarten",
        accent=(94, 210, 170),
        code="",
        clue="Die grünen Wandzeichen weisen den Weg aus dem Labyrinth.",
        description="Finde durch die Ruinen den Weg zum Ausgang.",
    ),
    Level(
        name="Das Echo-Labyrinth",
        accent=(160, 112, 224),
        code="",
        clue="",
        description="Finde den Ausgang im verschlungenen Kristallnetz.",
    ),
)
