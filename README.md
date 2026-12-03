# Die letzte Tür

Ein Python-3D-Escape-Spiel in der Kristallkammer. Es nutzt Panda3D direkt (ohne
Ursinas Shader- und Editor-Schicht) und kombiniert geladene Panda3D-Modelle mit
prozeduralen Kristallmeshes, Materialien und dynamischer Beleuchtung.

## Starten

Benötigt Python 3.12–3.14 sowie eine grafische Desktop-Umgebung.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Das Spiel startet in einem festen Fenster mit 1280 × 800 Pixeln.

## Steuerung

- **WASD** bewegen, **Maus** umsehen (Cursor wird während des Spiels verborgen
  und in der Fenstermitte gehalten)
- **E** lesen bzw. mit Hinweis, Schloss oder Tür interagieren
- Am Zahlenschloss Ziffern eingeben, mit **Enter** bestätigen; **Backspace**
  löscht eine Ziffer
- **Esc** pausiert das Spiel bzw. schließt Hinweis oder Schloss

Der Prototyp enthält die Kristallkammer mit Hinweis und Zahlenschloss, ein
verzweigtes Ruinenlabyrinth und ein größeres 8×8-Kristalllabyrinth mit
zusätzlichen Verbindungen. Kristallnischen geben schwaches farbiges Licht ab.
Jeder Raum hat einen eigenen Ausgang. Die separate Spoiler-Datei
`raum3_loesung.txt` enthält den Lösungsweg für Raum 3.

## Grafik und Performance

Der Code ist in `main.py` (Einstieg), `game.py` (Spielablauf und Eingabe),
`scene.py` (Raum, Materialien und Beleuchtung) sowie `settings.py`
(Levelkonfiguration) aufgeteilt. Die Szene kombiniert ein wiederverwendetes
Steinmodell, facettierte Kristalle und prozedurale Steintexturen.

Die Szene nutzt eine warme Deckenleuchte, das an der Kamera befestigte Licht
der sichtbaren Spielertaschenlampe und eine sehr schwache Umgebungsaufhellung,
damit dunkle Bereiche lesbar bleiben. Ein Personenschatten ist deaktiviert.
