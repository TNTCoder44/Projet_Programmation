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
        "Lire les couleurs dans cet ordre.",
        description="Trouve l'indice et ouvre le cadenas à code.",
    ),
    Level(
        name="Der vergessene Irrgarten",
        accent=(94, 210, 170),
        code="",
        clue="Les signes verts sur les murs indiquent le chemin pour sortir du labyrinthe.",
        description="Trouve le chemin vers la sortie à travers les ruines.",
    ),
    Level(
        name="Das Echo-Labyrinth",
        accent=(160, 112, 224),
        code="",
        clue="",
        description="Trouve la sortie dans le réseau de cristaux entrelacés.",
    ),
)
